// mutpoints counts, per function and method of the non-test Go files of a directory, the places the five default
// mutators of gremlins change (conditionals negation and boundary, arithmetic, increment and decrement, invert
// negatives), the calls it makes, and whether it holds SQL text. Output: file, owner, name, lines, mutation points,
// calls, statements, sql (0/1), points that compare with nil.
package main

import (
	"fmt"
	"go/ast"
	"go/parser"
	"go/token"
	"os"
	"path/filepath"
	"regexp"
	"strings"
)

var sql = regexp.MustCompile(`(?i)\b(select\s.+\sfrom|insert\s+into|update\s+\w+\s+set|delete\s+from)\b`)

func recv(e ast.Expr) string {
	switch x := e.(type) {
	case *ast.StarExpr:
		return recv(x.X)
	case *ast.IndexExpr:
		return recv(x.X)
	case *ast.Ident:
		return x.Name
	}
	return "?"
}

func main() {
	fset := token.NewFileSet()
	files, _ := filepath.Glob(filepath.Join(os.Args[1], "*.go"))
	for _, p := range files {
		if strings.HasSuffix(p, "_test.go") {
			continue
		}
		f, err := parser.ParseFile(fset, p, nil, 0)
		if err != nil {
			panic(err)
		}
		for _, d := range f.Decls {
			fn, ok := d.(*ast.FuncDecl)
			if !ok || fn.Body == nil {
				continue
			}
			owner := ""
			if fn.Recv != nil {
				owner = recv(fn.Recv.List[0].Type)
			}
			points, calls, stmts, hasSQL, nilp := 0, 0, 0, 0, 0
			ast.Inspect(fn.Body, func(n ast.Node) bool {
				switch x := n.(type) {
				case *ast.BinaryExpr:
					switch x.Op {
					case token.EQL, token.NEQ:
						points++
						if id, ok := x.Y.(*ast.Ident); ok && id.Name == "nil" {
							nilp++
						}
					case token.LSS, token.LEQ, token.GTR, token.GEQ:
						points += 2
					case token.ADD, token.SUB, token.MUL, token.QUO, token.REM:
						// gremlins skips + on strings only by type; counted here as an upper bound
						points++
					}
				case *ast.IncDecStmt:
					points++
				case *ast.UnaryExpr:
					if x.Op == token.SUB {
						points++
					}
				case *ast.CallExpr:
					calls++
				case *ast.BasicLit:
					if x.Kind == token.STRING && sql.MatchString(x.Value) {
						hasSQL = 1
					}
				case ast.Stmt:
					if _, block := x.(*ast.BlockStmt); !block {
						stmts++
					}
				}
				return true
			})
			fmt.Printf("%s\t%s\t%s\t%d\t%d\t%d\t%d\t%d\t%d\n", filepath.Base(p), owner, fn.Name.Name,
				fset.Position(fn.End()).Line-fset.Position(fn.Pos()).Line+1, points, calls, stmts, hasSQL, nilp)
		}
	}
}
