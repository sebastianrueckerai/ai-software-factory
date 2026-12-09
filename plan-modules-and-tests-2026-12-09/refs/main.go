package main

import (
	"bufio"
	"fmt"
	"go/ast"
	"go/types"
	"os"
	"path/filepath"
	"strings"

	"golang.org/x/tools/go/packages"
)

// usage: refs <module directory> <package pattern>...
// Writes to the current directory: refs.tsv (references between two files), same.tsv
// (references inside one file) and decls.tsv (declarations).
func main() {
	dir := os.Args[1]
	cfg := &packages.Config{
		Mode:  packages.NeedName | packages.NeedFiles | packages.NeedSyntax | packages.NeedTypes | packages.NeedTypesInfo | packages.NeedImports,
		Dir:   dir,
		Tests: true,
	}
	pkgs, err := packages.Load(cfg, os.Args[2:]...)
	if err != nil {
		panic(err)
	}
	refs, _ := os.Create("refs.tsv")
	defer refs.Close()
	rw := bufio.NewWriter(refs)
	defer rw.Flush()
	same, _ := os.Create("same.tsv")
	defer same.Close()
	sw := bufio.NewWriter(same)
	defer sw.Flush()
	decls, _ := os.Create("decls.tsv")
	defer decls.Close()
	dw := bufio.NewWriter(decls)
	defer dw.Flush()
	seenFile := map[string]bool{}
	seenDecl := map[string]bool{}
	for _, p := range pkgs {
		if len(p.Errors) > 0 {
			fmt.Fprintln(os.Stderr, p.ID, "errors:", len(p.Errors), p.Errors[0])
		}
		if strings.HasSuffix(p.ID, ".test") {
			continue
		}
		fset := p.Fset
		for _, f := range p.Syntax {
			fname := fset.Position(f.Pos()).Filename
			if seenFile[fname] {
				continue
			}
			seenFile[fname] = true
			from, _ := filepath.Rel(dir, fname)
			// enclosing top-level decl name for each ident
			for _, d := range f.Decls {
				encl := "-"
				switch x := d.(type) {
				case *ast.FuncDecl:
					encl = x.Name.Name
					if x.Recv != nil && len(x.Recv.List) > 0 {
						encl = recvName(x.Recv.List[0].Type) + "." + encl
					}
				case *ast.GenDecl:
					encl = "decl"
				}
				ast.Inspect(d, func(n ast.Node) bool {
					id, ok := n.(*ast.Ident)
					if !ok {
						return true
					}
					obj := p.TypesInfo.Uses[id]
					if obj == nil || obj.Pkg() == nil {
						return true
					}
					if !strings.Contains(obj.Pkg().Path(), "ai-software-factory") && !strings.HasPrefix(obj.Pkg().Path(), modPrefix(p.PkgPath)) {
						return true
					}
					kind, owner, top := classify(obj)
					if !top {
						return true
					}
					to, _ := filepath.Rel(dir, fset.Position(obj.Pos()).Filename)
					out := rw
					if to == from {
						out = sw
					}
					fmt.Fprintf(out, "%s\t%s\t%s\t%s\t%s\t%s\t%s\n", from, encl, to, obj.Pkg().Path(), owner, obj.Name(), kind)
					return true
				})
			}
			// declarations
			for id, obj := range p.TypesInfo.Defs {
				if obj == nil || obj.Pkg() == nil {
					continue
				}
				if fset.Position(id.Pos()).Filename != fname {
					continue
				}
				kind, owner, top := classify(obj)
				if !top {
					continue
				}
				key := fmt.Sprintf("%s\t%s\t%s\t%s\t%s", from, obj.Pkg().Path(), owner, obj.Name(), kind)
				if !seenDecl[key] {
					seenDecl[key] = true
					fmt.Fprintln(dw, key)
				}
			}
		}
	}
}

func modPrefix(p string) string {
	i := strings.Index(p, "/internal/")
	if i < 0 {
		return p
	}
	return p[:i]
}

func recvName(e ast.Expr) string {
	switch x := e.(type) {
	case *ast.StarExpr:
		return recvName(x.X)
	case *ast.Ident:
		return x.Name
	case *ast.IndexExpr:
		return recvName(x.X)
	}
	return "?"
}

// classify returns kind, owner type (for methods and fields), and whether obj is package-level API (func, type, var, const, method, field).
func classify(obj types.Object) (string, string, bool) {
	switch o := obj.(type) {
	case *types.Func:
		sig := o.Type().(*types.Signature)
		if r := sig.Recv(); r != nil {
			t := r.Type()
			if pt, ok := t.(*types.Pointer); ok {
				t = pt.Elem()
			}
			if n, ok := t.(*types.Named); ok {
				return "method", n.Obj().Name(), true
			}
			return "method", "?", true
		}
		return "func", "", o.Parent() == o.Pkg().Scope()
	case *types.TypeName:
		return "type", "", o.Parent() == o.Pkg().Scope()
	case *types.Var:
		if o.IsField() {
			return "field", "", true
		}
		return "var", "", o.Parent() == o.Pkg().Scope()
	case *types.Const:
		return "const", "", o.Parent() == o.Pkg().Scope()
	}
	return "", "", false
}
