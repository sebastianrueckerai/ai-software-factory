// declrange prints every top-level declaration of the non-test Go files of a directory:
// file, kind, owner (receiver), name, first line, last line (doc comment included).
package main

import (
	"fmt"
	"go/ast"
	"go/parser"
	"go/token"
	"os"
	"path/filepath"
	"strings"
)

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
		f, err := parser.ParseFile(fset, p, nil, parser.ParseComments)
		if err != nil {
			panic(err)
		}
		line := func(pos token.Pos) int { return fset.Position(pos).Line }
		base := filepath.Base(p)
		for _, d := range f.Decls {
			switch d := d.(type) {
			case *ast.FuncDecl:
				first := d.Pos()
				if d.Doc != nil {
					first = d.Doc.Pos()
				}
				kind, owner := "func", ""
				if d.Recv != nil {
					kind, owner = "method", recv(d.Recv.List[0].Type)
				}
				fmt.Printf("%s\t%s\t%s\t%s\t%d\t%d\n", base, kind, owner, d.Name.Name, line(first), line(d.End()))
			case *ast.GenDecl:
				for _, s := range d.Specs {
					first, last := s.Pos(), s.End()
					if len(d.Specs) == 1 {
						first, last = d.Pos(), d.End()
						if d.Doc != nil {
							first = d.Doc.Pos()
						}
					}
					switch s := s.(type) {
					case *ast.TypeSpec:
						if s.Doc != nil {
							first = s.Doc.Pos()
						}
						fmt.Printf("%s\ttype\t\t%s\t%d\t%d\n", base, s.Name.Name, line(first), line(last))
					case *ast.ValueSpec:
						if s.Doc != nil {
							first = s.Doc.Pos()
						}
						k := "var"
						if d.Tok == token.CONST {
							k = "const"
						}
						for _, n := range s.Names {
							fmt.Printf("%s\t%s\t\t%s\t%d\t%d\n", base, k, n.Name, line(first), line(last))
						}
					}
				}
			}
		}
	}
}
