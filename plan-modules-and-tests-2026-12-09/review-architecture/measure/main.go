// measure loads the type-checked module and writes structural facts as TSV.
// Usage: measure <code-dir> <out-dir>
package main

import (
	"fmt"
	"go/ast"
	"go/token"
	"go/types"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"golang.org/x/tools/go/packages"
)

const mod = "github.com/sebastianrueckerai/ai-software-factory-code"

func short(p string) string {
	p = strings.TrimPrefix(p, mod)
	p = strings.TrimPrefix(p, "/")
	if p == "" {
		return "."
	}
	return p
}

type objInfo struct {
	pkg, name, kind, file string
	exported               bool
	recv                   string // for methods and fields: owning named type
	lines                  int
}

func main() {
	dir, out := os.Args[1], os.Args[2]
	cfg := &packages.Config{
		Mode:  packages.NeedName | packages.NeedFiles | packages.NeedSyntax | packages.NeedTypes | packages.NeedTypesInfo | packages.NeedImports | packages.NeedDeps | packages.NeedModule,
		Dir:   dir,
		Tests: true,
	}
	pkgs, err := packages.Load(cfg, "./...")
	if err != nil {
		panic(err)
	}
	// With Tests=true a package P appears as P and "P [P.test]" (the latter
	// includes _test.go files of package P) and P_test. Prefer the test
	// variant so every file is seen once, with full type info.
	best := map[string]*packages.Package{}
	for _, p := range pkgs {
		if strings.HasSuffix(p.ID, ".test") {
			continue
		}
		if len(p.Errors) > 0 {
			fmt.Fprintln(os.Stderr, "errors in", p.ID, p.Errors[0])
		}
		key := p.PkgPath
		if cur, ok := best[key]; !ok || len(p.Syntax) > len(cur.Syntax) {
			best[key] = p
		}
	}
	var keys []string
	for k := range best {
		keys = append(keys, k)
	}
	sort.Strings(keys)

	// Objects are distinct between a package and its test variant, so key
	// declarations by position.
	type posKey struct {
		file string
		off  int
	}
	decl := map[posKey]*objInfo{}
	var fset *token.FileSet
	rel := func(f string) string {
		r, err := filepath.Rel(dir, f)
		if err != nil {
			return f
		}
		return r
	}
	key := func(pos token.Pos) posKey {
		p := fset.Position(pos)
		return posKey{rel(p.Filename), p.Offset}
	}

	typesF, _ := os.Create(filepath.Join(out, "types.tsv"))
	fmt.Fprintln(typesF, "pkg\ttype\tkind\tfields\tmethods\tmethod_files\tmethod_lines\tdecl_file")
	ifaceF, _ := os.Create(filepath.Join(out, "ifaces.tsv"))
	fmt.Fprintln(ifaceF, "pkg\tinterface\tmethods\timpl_prod\timpl_test\tdecl_file\timpl_names")
	symF, _ := os.Create(filepath.Join(out, "symbols.tsv"))
	fmt.Fprintln(symF, "pkg\tname\tkind\trecv\tfile\texported\tlines")
	funcF, _ := os.Create(filepath.Join(out, "funcs.tsv"))
	fmt.Fprintln(funcF, "pkg\tfile\trecv\tname\tlines")
	globF, _ := os.Create(filepath.Join(out, "globals.tsv"))
	fmt.Fprintln(globF, "pkg\tname\tfile\ttype")
	refF, _ := os.Create(filepath.Join(out, "refs.tsv"))
	fmt.Fprintln(refF, "from_pkg\tfrom_file\tfrom_test\tfrom_decl\tto_pkg\tto_file\tto_kind\tto_recv\tto_name\tto_exported\tcount")
	fileF, _ := os.Create(filepath.Join(out, "files.tsv"))
	fmt.Fprintln(fileF, "pkg\tfile\ttest\tlines")

	type namedT struct {
		pkg  string
		name string
		t    *types.Named
		test bool
		file string
	}
	var allNamed []namedT
	_ = allNamed
	type ifaceT struct {
		pkg, name, file string
		t               *types.Interface
		named           *types.Named
	}
	var allIfaces []ifaceT

	// Pass 1: declarations.
	for _, k := range keys {
		p := best[k]
		if !strings.HasPrefix(p.PkgPath, mod) {
			continue
		}
		fset = p.Fset
		sp := short(p.PkgPath)
		methodsOf := map[string][]*objInfo{}
		for _, f := range p.Syntax {
			fn := rel(p.Fset.Position(f.Pos()).Filename)
			isTest := strings.HasSuffix(fn, "_test.go")
			fmt.Fprintf(fileF, "%s\t%s\t%v\t%d\n", sp, fn, isTest, p.Fset.Position(f.End()).Line)
			for _, d := range f.Decls {
				switch d := d.(type) {
				case *ast.FuncDecl:
					o := p.TypesInfo.Defs[d.Name]
					if o == nil {
						continue
					}
					lines := p.Fset.Position(d.End()).Line - p.Fset.Position(d.Pos()).Line + 1
					oi := &objInfo{pkg: sp, name: d.Name.Name, kind: "func", file: fn, exported: d.Name.IsExported(), lines: lines}
					if d.Recv != nil && len(d.Recv.List) > 0 {
						oi.kind = "method"
						t := d.Recv.List[0].Type
						if s, ok := t.(*ast.StarExpr); ok {
							t = s.X
						}
						if ix, ok := t.(*ast.IndexExpr); ok {
							t = ix.X
						}
						if id, ok := t.(*ast.Ident); ok {
							oi.recv = id.Name
						}
						if !isTest {
							methodsOf[oi.recv] = append(methodsOf[oi.recv], oi)
						}
					}
					decl[key(o.Pos())] = oi
					fmt.Fprintf(funcF, "%s\t%s\t%s\t%s\t%d\n", sp, fn, oi.recv, oi.name, lines)
				case *ast.GenDecl:
					for _, s := range d.Specs {
						switch s := s.(type) {
						case *ast.TypeSpec:
							o := p.TypesInfo.Defs[s.Name]
							if o == nil {
								continue
							}
							oi := &objInfo{pkg: sp, name: s.Name.Name, kind: "type", file: fn, exported: s.Name.IsExported(),
								lines: p.Fset.Position(s.End()).Line - p.Fset.Position(s.Pos()).Line + 1}
							decl[key(o.Pos())] = oi
							if tn, ok := o.(*types.TypeName); ok {
								if nt, ok := tn.Type().(*types.Named); ok {
									allNamed = append(allNamed, namedT{sp, s.Name.Name, nt, isTest, fn})
									if it, ok := nt.Underlying().(*types.Interface); ok && !isTest {
										allIfaces = append(allIfaces, ifaceT{sp, s.Name.Name, fn, it, nt})
									}
								}
							}
							// fields and interface methods
							switch u := s.Type.(type) {
							case *ast.StructType:
								for _, fl := range u.Fields.List {
									for _, n := range fl.Names {
										if fo := p.TypesInfo.Defs[n]; fo != nil {
											decl[key(fo.Pos())] = &objInfo{pkg: sp, name: n.Name, kind: "field", file: fn, exported: n.IsExported(), recv: s.Name.Name}
										}
									}
								}
							case *ast.InterfaceType:
								for _, fl := range u.Methods.List {
									for _, n := range fl.Names {
										if fo := p.TypesInfo.Defs[n]; fo != nil {
											decl[key(fo.Pos())] = &objInfo{pkg: sp, name: n.Name, kind: "imethod", file: fn, exported: n.IsExported(), recv: s.Name.Name}
										}
									}
								}
							}
						case *ast.ValueSpec:
							kind := "var"
							if d.Tok == token.CONST {
								kind = "const"
							}
							for _, n := range s.Names {
								if n.Name == "_" {
									continue
								}
								o := p.TypesInfo.Defs[n]
								if o == nil {
									continue
								}
								decl[key(o.Pos())] = &objInfo{pkg: sp, name: n.Name, kind: kind, file: fn, exported: n.IsExported()}
								if kind == "var" && !isTest {
									fmt.Fprintf(globF, "%s\t%s\t%s\t%s\n", sp, n.Name, fn, types.TypeString(o.Type(), func(*types.Package) string { return "" }))
								}
							}
						}
					}
				}
			}
		}
		// type table
		for _, f := range p.Syntax {
			fn := rel(p.Fset.Position(f.Pos()).Filename)
			if strings.HasSuffix(fn, "_test.go") {
				continue
			}
			for _, d := range f.Decls {
				gd, ok := d.(*ast.GenDecl)
				if !ok {
					continue
				}
				for _, s := range gd.Specs {
					ts, ok := s.(*ast.TypeSpec)
					if !ok {
						continue
					}
					kind, fields := "other", 0
					switch u := ts.Type.(type) {
					case *ast.StructType:
						kind = "struct"
						for _, fl := range u.Fields.List {
							if len(fl.Names) == 0 {
								fields++
							}
							fields += len(fl.Names)
						}
					case *ast.InterfaceType:
						kind = "interface"
						if tn, ok := p.TypesInfo.Defs[ts.Name].(*types.TypeName); ok {
							if it, ok := tn.Type().Underlying().(*types.Interface); ok {
								fields = it.NumMethods()
							}
						}
					}
					ms := methodsOf[ts.Name.Name]
					mf := map[string]bool{}
					ml := 0
					for _, m := range ms {
						mf[m.file] = true
						ml += m.lines
					}
					fmt.Fprintf(typesF, "%s\t%s\t%s\t%d\t%d\t%d\t%d\t%s\n", sp, ts.Name.Name, kind, fields, len(ms), len(mf), ml, fn)
				}
			}
		}
	}
	for _, oi := range decl {
		fmt.Fprintf(symF, "%s\t%s\t%s\t%s\t%s\t%v\t%d\n", oi.pkg, oi.name, oi.kind, oi.recv, oi.file, oi.exported, oi.lines)
	}

	// Interfaces: production implementers from a load without tests (one
	// type universe), test implementers per test variant.
	prodImpl := map[string][]string{}
	{
		pc := &packages.Config{Mode: cfg.Mode, Dir: dir}
		pp, err := packages.Load(pc, "./...")
		if err != nil {
			panic(err)
		}
		type nt struct {
			id string
			t  types.Type
		}
		var named []nt
		ifs := map[string]*types.Interface{}
		for _, p := range pp {
			if !strings.HasPrefix(p.PkgPath, mod) {
				continue
			}
			moduleIfaces(p, map[string]bool{}, ifs)
			sc := p.Types.Scope()
			for _, n := range sc.Names() {
				if tn, ok := sc.Lookup(n).(*types.TypeName); ok && !tn.IsAlias() {
					if _, isI := tn.Type().Underlying().(*types.Interface); !isI {
						named = append(named, nt{short(p.PkgPath) + "." + n, tn.Type()})
					}
				}
			}
		}
		for id, it := range ifs {
			for _, n := range named {
				if impl(n.t, it) {
					prodImpl[id] = append(prodImpl[id], n.id)
				}
			}
		}
	}
	testImpl := map[string]map[string]bool{}
	for _, k := range keys {
		p := best[k]
		if !strings.HasPrefix(p.PkgPath, mod) {
			continue
		}
		ifs := map[string]*types.Interface{}
		moduleIfaces(p, map[string]bool{}, ifs)
		sc := p.Types.Scope()
		for _, n := range sc.Names() {
			tn, ok := sc.Lookup(n).(*types.TypeName)
			if !ok || tn.IsAlias() || !strings.HasSuffix(p.Fset.Position(tn.Pos()).Filename, "_test.go") {
				continue
			}
			if _, isI := tn.Type().Underlying().(*types.Interface); isI {
				continue
			}
			for id, it := range ifs {
				if impl(tn.Type(), it) {
					if testImpl[id] == nil {
						testImpl[id] = map[string]bool{}
					}
					testImpl[id][short(p.PkgPath)+"."+n] = true
				}
			}
		}
	}
	for _, it := range allIfaces {
		if it.t.NumMethods() == 0 {
			continue
		}
		id := it.pkg + "." + it.name
		sort.Strings(prodImpl[id])
		fmt.Fprintf(ifaceF, "%s\t%s\t%d\t%d\t%d\t%s\t%s\n", it.pkg, it.name, it.t.NumMethods(), len(prodImpl[id]), len(testImpl[id]), it.file, strings.Join(prodImpl[id], ","))
	}

	writeSQL(dir, out, best, loadTables(dir))

	// Pass 2: references.
	type refKey struct {
		fromPkg, fromFile, fromDecl string
		to                          *objInfo
	}
	refs := map[refKey]int{}
	for _, k := range keys {
		p := best[k]
		if !strings.HasPrefix(p.PkgPath, mod) {
			continue
		}
		fset = p.Fset
		sp := short(p.PkgPath)
		for _, f := range p.Syntax {
			fn := rel(p.Fset.Position(f.Pos()).Filename)
			for _, d := range f.Decls {
				dn := ""
				if fd, ok := d.(*ast.FuncDecl); ok {
					dn = fd.Name.Name
					if fd.Recv != nil && len(fd.Recv.List) > 0 {
						t := fd.Recv.List[0].Type
						if s, ok := t.(*ast.StarExpr); ok {
							t = s.X
						}
						if id, ok := t.(*ast.Ident); ok {
							dn = id.Name + "." + dn
						}
					}
				}
				ast.Inspect(d, func(n ast.Node) bool {
					id, ok := n.(*ast.Ident)
					if !ok {
						return true
					}
					o := p.TypesInfo.Uses[id]
					if o == nil || o.Pkg() == nil || !strings.HasPrefix(o.Pkg().Path(), mod) {
						return true
					}
					// generic instantiation: map back to origin
					switch v := o.(type) {
					case *types.Func:
						o = v.Origin()
					case *types.Var:
						o = v.Origin()
					}
					oi := decl[key(o.Pos())]
					if oi == nil {
						return true
					}
					refs[refKey{sp, fn, dn, oi}]++
					return true
				})
			}
		}
	}
	for rk, c := range refs {
		fmt.Fprintf(refF, "%s\t%s\t%v\t%s\t%s\t%s\t%s\t%s\t%s\t%v\t%d\n", rk.fromPkg, rk.fromFile, strings.HasSuffix(rk.fromFile, "_test.go"), rk.fromDecl,
			rk.to.pkg, rk.to.file, rk.to.kind, rk.to.recv, rk.to.name, rk.to.exported, c)
	}
}

func impl(t types.Type, it *types.Interface) bool {
	return types.Implements(t, it) || types.Implements(types.NewPointer(t), it)
}

// moduleIfaces lists the named non-empty interfaces of p and its transitive
// module imports, keyed "pkg.Name".
func moduleIfaces(p *packages.Package, seen map[string]bool, out map[string]*types.Interface) {
	if seen[p.ID] || !strings.HasPrefix(p.PkgPath, mod) {
		return
	}
	seen[p.ID] = true
	sc := p.Types.Scope()
	for _, n := range sc.Names() {
		if tn, ok := sc.Lookup(n).(*types.TypeName); ok && !tn.IsAlias() {
			if it, ok := tn.Type().Underlying().(*types.Interface); ok && it.NumMethods() > 0 {
				if _, isTP := tn.Type().(*types.TypeParam); !isTP {
					out[short(p.PkgPath)+"."+n] = it
				}
			}
		}
	}
	for _, ip := range p.Imports {
		moduleIfaces(ip, seen, out)
	}
}
