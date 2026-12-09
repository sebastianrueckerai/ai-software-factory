// declgraph writes the declaration graph of one package directory of the code repository:
//   dg-decls.tsv: id, file, kind, owner, name, first line, last line, external import paths it uses (comma list)
//   dg-edges.tsv: from id, to id, where ("sig" for a type's spec or a func's signature, "body" else)
// Top-level objects only; a method's id is Owner.Name; a field or interface method counts as its type.
// usage: declgraph <checkout> <package dir, e.g. ./internal/factoryd>
package main

import (
	"bufio"
	"fmt"
	"go/ast"
	"go/types"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"golang.org/x/tools/go/packages"
)

func main() {
	dir := os.Args[1]
	cfg := &packages.Config{Mode: packages.NeedName | packages.NeedFiles | packages.NeedSyntax | packages.NeedTypes | packages.NeedTypesInfo | packages.NeedImports, Dir: dir}
	pkgs, err := packages.Load(cfg, os.Args[2])
	if err != nil || len(pkgs) != 1 {
		panic(fmt.Sprint(err, len(pkgs)))
	}
	p := pkgs[0]
	info, fset := p.TypesInfo, p.Fset
	// owner type of a field or interface method
	owner := map[types.Object]string{}
	for _, name := range p.Types.Scope().Names() {
		tn, ok := p.Types.Scope().Lookup(name).(*types.TypeName)
		if !ok {
			continue
		}
		var walk func(t types.Type, seen map[types.Type]bool)
		walk = func(t types.Type, seen map[types.Type]bool) {
			if seen[t] {
				return
			}
			seen[t] = true
			switch u := t.(type) {
			case *types.Struct:
				for i := 0; i < u.NumFields(); i++ {
					owner[u.Field(i)] = name
					if _, named := u.Field(i).Type().(*types.Named); !named {
						walk(u.Field(i).Type(), seen)
					}
				}
			case *types.Interface:
				for i := 0; i < u.NumExplicitMethods(); i++ {
					owner[u.ExplicitMethod(i)] = name
				}
			case *types.Pointer:
				walk(u.Elem(), seen)
			case *types.Slice:
				walk(u.Elem(), seen)
			case *types.Map:
				walk(u.Elem(), seen)
			}
		}
		walk(tn.Type().Underlying(), map[types.Type]bool{})
	}
	id := func(obj types.Object) string {
		if obj == nil || obj.Pkg() != p.Types {
			return ""
		}
		if o, ok := owner[obj]; ok {
			return o
		}
		if f, ok := obj.(*types.Func); ok {
			if r := f.Type().(*types.Signature).Recv(); r != nil {
				t := r.Type()
				if pt, ok := t.(*types.Pointer); ok {
					t = pt.Elem()
				}
				if n, ok := t.(*types.Named); ok {
					return n.Obj().Name() + "." + f.Name()
				}
				return ""
			}
		}
		if obj.Parent() != p.Types.Scope() {
			return ""
		}
		return obj.Name()
	}
	dw, _ := os.Create("dg-decls.tsv")
	ew, _ := os.Create("dg-edges.tsv")
	db, eb := bufio.NewWriter(dw), bufio.NewWriter(ew)
	defer db.Flush()
	defer eb.Flush()
	edges := map[string]bool{}
	emit := func(file, kind, own, name string, node ast.Node, doc *ast.CommentGroup, sig, body ast.Node) {
		self := name
		if own != "" {
			self = own + "." + name
		}
		first := fset.Position(node.Pos()).Line
		if doc != nil {
			first = fset.Position(doc.Pos()).Line
		}
		ext := map[string]bool{}
		scan := func(n ast.Node, where string) {
			if n == nil {
				return
			}
			ast.Inspect(n, func(n ast.Node) bool {
				idn, ok := n.(*ast.Ident)
				if !ok {
					return true
				}
				obj := info.Uses[idn]
				if obj == nil {
					return true
				}
				if obj.Pkg() != nil && obj.Pkg() != p.Types {
					ext[obj.Pkg().Path()] = true
					return true
				}
				if to := id(obj); to != "" && to != self {
					k := self + "\t" + to + "\t" + where
					if !edges[k] {
						edges[k] = true
						fmt.Fprintln(eb, k)
					}
				}
				return true
			})
		}
		scan(sig, "sig")
		scan(body, "body")
		var es []string
		for e := range ext {
			es = append(es, e)
		}
		sort.Strings(es)
		fmt.Fprintf(db, "%s\t%s\t%s\t%s\t%s\t%d\t%d\t%s\n", self, file, kind, own, name, first, fset.Position(node.End()).Line, strings.Join(es, ","))
	}
	for _, f := range p.Syntax {
		file := filepath.Base(fset.Position(f.Pos()).Filename)
		for _, d := range f.Decls {
			switch d := d.(type) {
			case *ast.FuncDecl:
				kind, own := "func", ""
				if d.Recv != nil {
					kind = "method"
					if o := info.Defs[d.Name]; o != nil {
						if s := id(o); strings.Contains(s, ".") {
							own = s[:strings.Index(s, ".")]
						}
					}
				}
				var recv ast.Node
				if d.Recv != nil {
					recv = d.Recv
				}
				emit(file, kind, own, d.Name.Name, d, d.Doc, d.Type, d.Body)
				_ = recv
			case *ast.GenDecl:
				for _, s := range d.Specs {
					doc := d.Doc
					var node ast.Node = d
					if len(d.Specs) > 1 {
						node, doc = s, nil
					}
					switch s := s.(type) {
					case *ast.TypeSpec:
						if s.Doc != nil {
							doc = s.Doc
						}
						emit(file, "type", "", s.Name.Name, node, doc, s.Type, nil)
					case *ast.ValueSpec:
						if s.Doc != nil {
							doc = s.Doc
						}
						k := "var"
						if d.Tok.String() == "const" {
							k = "const"
						}
						for _, n := range s.Names {
							emit(file, k, "", n.Name, node, doc, s, nil)
						}
					}
				}
			}
		}
	}
}
