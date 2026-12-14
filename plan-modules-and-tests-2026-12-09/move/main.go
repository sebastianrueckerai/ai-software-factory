// Command move moves files or top-level declarations of one Go package to
// another package of the same module, below it, and changes the code that
// uses them: qualifiers, imports, and the names it must export.
//
//	move <module dir> <target dir> <item>...
//
// An item is a file of the source package, moved whole (a test file
// too), or file.go:Name@dest.go, one top-level declaration moved into
// dest.go of the target. A whole file loses the prefix <target name>_ of
// its base name. Every item has the same source package.
//
// It refuses, and changes nothing, when the moved code reaches a name of
// the source package that stays, when a method and its type part, when a
// name it must export or qualify collides, or when a test file that stays
// uses a test name that moves.
package main

import (
	"bytes"
	"fmt"
	"go/ast"
	"go/format"
	"go/parser"
	"go/token"
	"go/types"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
	"unicode"

	"golang.org/x/tools/go/ast/astutil"
	"golang.org/x/tools/go/packages"
	"golang.org/x/tools/imports"
)

type edit struct {
	start, end int
	text       string
}

type declItem struct {
	file, name, dest string
}

type key struct {
	file string
	off  int
}

func main() {
	if len(os.Args) < 4 {
		fmt.Fprintln(os.Stderr, "usage: move <module dir> <target dir> <file.go | file.go:Name@dest.go>...")
		os.Exit(2)
	}
	if err := run(os.Args[1], os.Args[2], os.Args[3:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func run(root, targetDir string, items []string) error {
	root, _ = filepath.Abs(root)
	cfg := &packages.Config{
		Mode:  packages.NeedName | packages.NeedFiles | packages.NeedCompiledGoFiles | packages.NeedSyntax | packages.NeedTypes | packages.NeedTypesInfo | packages.NeedImports | packages.NeedModule,
		Dir:   root,
		Tests: true,
	}
	pkgs, err := packages.Load(cfg, "./...")
	if err != nil {
		return err
	}
	var loadErrs []string
	packages.Visit(pkgs, nil, func(p *packages.Package) {
		for _, e := range p.Errors {
			loadErrs = append(loadErrs, e.Error())
		}
	})
	if len(loadErrs) > 0 {
		return fmt.Errorf("the module does not build:\n%s", strings.Join(loadErrs, "\n"))
	}
	modPath := ""
	for _, p := range pkgs {
		if p.Module != nil {
			modPath = p.Module.Path
			break
		}
	}
	targetPath := modPath + "/" + filepath.ToSlash(targetDir)
	targetName := filepath.Base(targetDir)

	var wholeFiles []string
	var decls []declItem
	for _, it := range items {
		if f, rest, ok := strings.Cut(it, ":"); ok {
			name, dest, ok := strings.Cut(rest, "@")
			if !ok {
				return fmt.Errorf("%s: a declaration item is file.go:Name@dest.go", it)
			}
			decls = append(decls, declItem{filepath.Join(root, f), name, dest})
		} else {
			wholeFiles = append(wholeFiles, filepath.Join(root, it))
		}
	}

	// Every file and its syntax, once.
	type fileInfo struct {
		pkg  *packages.Package
		syn  *ast.File
		path string
	}
	files := map[string]fileInfo{}
	var all []*packages.Package
	packages.Visit(pkgs, nil, func(p *packages.Package) {
		if !strings.HasPrefix(p.PkgPath, modPath) || strings.HasSuffix(p.ID, ".test") {
			return
		}
		all = append(all, p)
		for i, f := range p.Syntax {
			path := p.CompiledGoFiles[i]
			if _, ok := files[path]; !ok || strings.HasSuffix(p.ID, ".test]") {
				files[path] = fileInfo{p, f, path}
			}
		}
	})
	pkgNames := map[string]string{}
	packages.Visit(pkgs, nil, func(p *packages.Package) { pkgNames[p.PkgPath] = p.Name })
	srcPath := ""
	for _, f := range append(slices.Clone(wholeFiles), declFiles(decls)...) {
		fi, ok := files[f]
		if !ok {
			return fmt.Errorf("%s is no file of the module", f)
		}
		p := strings.TrimSuffix(fi.pkg.PkgPath, "_test")
		if srcPath == "" {
			srcPath = p
		} else if srcPath != p {
			return fmt.Errorf("the items come from %s and %s: one source package per run", srcPath, p)
		}
	}
	srcName := filepath.Base(srcPath)
	fset := pkgs[0].Fset
	pos := func(p token.Pos) key {
		ps := fset.Position(p)
		return key{ps.Filename, ps.Offset}
	}

	// The moved ranges: whole files, and each moved declaration's range.
	type span struct {
		file       string
		start, end int
		dest       string
		group      bool // a spec of a parenthesised group
		tok        token.Token
	}
	var spans []span
	movedFile := map[string]bool{}
	for _, f := range wholeFiles {
		movedFile[f] = true
	}
	for _, d := range decls {
		fi := files[d.file]
		found := false
		for _, decl := range fi.syn.Decls {
			switch decl := decl.(type) {
			case *ast.FuncDecl:
				if decl.Recv == nil && decl.Name.Name == d.name {
					spans = append(spans, span{file: d.file, start: off(fset, docOr(decl.Doc, decl.Pos())), end: off(fset, decl.End()), dest: d.dest, tok: token.FUNC})
					found = true
				}
			case *ast.GenDecl:
				for _, s := range decl.Specs {
					var names []*ast.Ident
					var doc, comment *ast.CommentGroup
					switch s := s.(type) {
					case *ast.TypeSpec:
						names, doc, comment = []*ast.Ident{s.Name}, s.Doc, s.Comment
					case *ast.ValueSpec:
						names, doc, comment = s.Names, s.Doc, s.Comment
					}
					if !slices.ContainsFunc(names, func(n *ast.Ident) bool { return n.Name == d.name }) {
						continue
					}
					if len(names) > 1 {
						return fmt.Errorf("%s:%s shares its spec with other names: split it first", d.file, d.name)
					}
					found = true
					if decl.Lparen.IsValid() && len(decl.Specs) > 1 {
						end := s.End()
						if comment != nil {
							end = comment.End()
						}
						spans = append(spans, span{file: d.file, start: off(fset, docOr(doc, s.Pos())), end: off(fset, end), dest: d.dest, group: true, tok: decl.Tok})
					} else {
						end := decl.End()
						if comment != nil && comment.End() > end {
							end = comment.End()
						}
						spans = append(spans, span{file: d.file, start: off(fset, docOr(decl.Doc, decl.Pos())), end: off(fset, end), dest: d.dest, tok: decl.Tok})
					}
				}
			}
		}
		if !found {
			return fmt.Errorf("%s has no top-level declaration %s", d.file, d.name)
		}
	}
	inMoved := func(k key) bool {
		if movedFile[k.file] {
			return true
		}
		for _, s := range spans {
			if s.file == k.file && k.off >= s.start && k.off < s.end {
				return true
			}
		}
		return false
	}

	// The moved objects: package-level names and the fields and methods of
	// moved types, by their declaring position.
	moved := map[key]types.Object{}
	var refusals []string
	for _, p := range all {
		if strings.TrimSuffix(p.PkgPath, "_test") != srcPath {
			continue
		}
		for id, obj := range p.TypesInfo.Defs {
			if obj == nil || !inMoved(pos(id.Pos())) {
				continue
			}
			switch o := obj.(type) {
			case *types.Func:
				if recv := o.Signature().Recv(); recv != nil {
					if !inMoved(pos(namedOf(recv.Type()).Obj().Pos())) {
						refusals = append(refusals, fmt.Sprintf("method %s moves, its type %s stays", o.Name(), namedOf(recv.Type()).Obj().Name()))
					}
				}
				moved[pos(id.Pos())] = obj
			case *types.Var:
				if o.IsField() || o.Parent() == o.Pkg().Scope() {
					moved[pos(id.Pos())] = obj
				}
			case *types.TypeName, *types.Const:
				if obj.Parent() == obj.Pkg().Scope() {
					moved[pos(id.Pos())] = obj
				}
			}
		}
		// a method that stays on a type that moves
		for id, obj := range p.TypesInfo.Defs {
			if f, ok := obj.(*types.Func); ok && f.Signature().Recv() != nil && !inMoved(pos(id.Pos())) {
				if n := namedOf(f.Signature().Recv().Type()); n != nil && inMoved(pos(n.Obj().Pos())) {
					refusals = append(refusals, fmt.Sprintf("method %s.%s stays in %s, its type moves", n.Obj().Name(), f.Name(), fset.Position(id.Pos()).Filename))
				}
			}
		}
	}

	// Uses: upward from moved code, and the moved names that code which
	// stays uses.
	exportNeeded := map[key]types.Object{}
	type use struct {
		id  *ast.Ident
		obj types.Object
		fi  string
	}
	var outsideUses []use
	seenUse := map[key]bool{}
	for path, fi := range files {
		info := fi.pkg.TypesInfo
		ast.Inspect(fi.syn, func(n ast.Node) bool {
			id, ok := n.(*ast.Ident)
			if !ok {
				return true
			}
			obj := info.Uses[id]
			if obj == nil || obj.Pkg() == nil {
				return true
			}
			k := pos(id.Pos())
			if seenUse[k] {
				return true
			}
			seenUse[k] = true
			ok2 := pos(obj.Pos())
			_, isMoved := moved[ok2]
			here := inMoved(k)
			switch {
			case here && !inMoved(ok2) && strings.TrimSuffix(obj.Pkg().Path(), "_test") == srcPath && !isPkgName(obj):
				if !strings.HasSuffix(path, "_test.go") || fi.pkg.Name == srcName {
					refusals = append(refusals, fmt.Sprintf("%s:%d reaches %s, which stays in %s", rel(root, path), fset.Position(id.Pos()).Line, obj.Name(), srcName))
				}
			case !here && isMoved:
				outsideUses = append(outsideUses, use{id, obj, path})
				if !obj.Exported() {
					exportNeeded[ok2] = obj
				}
				if strings.HasSuffix(fset.Position(obj.Pos()).Filename, "_test.go") && fi.pkg.Name == srcName {
					refusals = append(refusals, fmt.Sprintf("%s:%d uses the test name %s, which moves", rel(root, path), fset.Position(id.Pos()).Line, obj.Name()))
				}
			}
			return true
		})
	}

	// New names for what must be exported.
	newName := map[key]string{}
	for k, obj := range exportNeeded {
		r := []rune(obj.Name())
		r[0] = unicode.ToUpper(r[0])
		n := string(r)
		if v, isVar := obj.(*types.Var); (isVar && v.IsField()) || isMethod(obj) {
			if clash := fieldOrMethodClash(obj, n); clash {
				refusals = append(refusals, fmt.Sprintf("%s cannot become %s: the type has that name", obj.Name(), n))
			}
		} else {
			for _, o := range moved {
				if o.Name() == n && o.Parent() == o.Pkg().Scope() {
					refusals = append(refusals, fmt.Sprintf("%s cannot become %s: a moved name has it", obj.Name(), n))
				}
			}
		}
		newName[k] = n
	}
	// An exported type's embedded fields take its new name, and an
	// exported interface method's implementations take the method's.
	for k, obj := range exportNeeded {
		n := newName[k]
		switch o := obj.(type) {
		case *types.TypeName:
			for _, p := range all {
				for _, d := range p.TypesInfo.Defs {
					if v, ok := d.(*types.Var); ok && v.Embedded() && v.Name() == o.Name() {
						if nt := namedOf(v.Type()); nt != nil && nt.Obj() == o {
							newName[pos(v.Pos())] = n
						}
					}
				}
				for _, u := range p.TypesInfo.Uses {
					if v, ok := u.(*types.Var); ok && v.Embedded() && v.Name() == o.Name() {
						if nt := namedOf(v.Type()); nt != nil && nt.Obj() == o {
							newName[pos(v.Pos())] = n
						}
					}
				}
			}
		case *types.Func:
			recv := o.Signature().Recv()
			if recv == nil {
				continue
			}
			iface, ok := recv.Type().Underlying().(*types.Interface)
			if !ok {
				continue
			}
			for _, p := range all {
				for _, d := range p.TypesInfo.Defs {
					m, ok := d.(*types.Func)
					if !ok || m.Name() != o.Name() || m.Signature().Recv() == nil || m.Pkg() != o.Pkg() {
						continue
					}
					t := m.Signature().Recv().Type()
					if types.Implements(t, iface) || types.Implements(types.NewPointer(t), iface) {
						newName[pos(m.Pos())] = n
					}
				}
			}
		}
	}
	// A top-level name the target already declares.
	for _, p := range all {
		if p.PkgPath != targetPath {
			continue
		}
		for k, o := range moved {
			if o.Parent() != o.Pkg().Scope() {
				continue
			}
			n := o.Name()
			if nn, ok := newName[k]; ok {
				n = nn
			}
			if p.Types.Scope().Lookup(n) != nil {
				refusals = append(refusals, fmt.Sprintf("%s: %s declares %s already", o.Name(), targetPath, n))
			}
		}
	}
	slices.Sort(refusals)
	refusals = slices.Compact(refusals)
	if len(refusals) > 0 {
		return fmt.Errorf("refused:\n  %s", strings.Join(refusals, "\n  "))
	}

	// Edits per file.
	edits := map[string][]edit{}
	needsImport := map[string]bool{}
	seen := map[key]bool{}
	for path, fi := range files {
		info := fi.pkg.TypesInfo
		var stack []ast.Node
		ast.Inspect(fi.syn, func(n ast.Node) bool {
			if n == nil {
				stack = stack[:len(stack)-1]
				return true
			}
			stack = append(stack, n)
			id, ok := n.(*ast.Ident)
			if !ok {
				return true
			}
			k := pos(id.Pos())
			if seen[k] {
				return true
			}
			obj := info.Uses[id]
			def := false
			if obj == nil {
				obj, def = info.Defs[id], true
			}
			if obj == nil {
				return true
			}
			ok2 := pos(obj.Pos())
			name := id.Name
			if nn, ok := newName[ok2]; ok {
				name = nn
			}
			o, isMoved := moved[ok2]
			pkgLevel := isMoved && o.Parent() != nil && o.Parent() == o.Pkg().Scope()
			here := inMoved(k)
			switch {
			case def || !pkgLevel || here:
				if name != id.Name {
					seen[k] = true
					edits[path] = append(edits[path], edit{k.off, k.off + len(id.Name), name})
				}
				// a moved external test file names the source package's moved
				// names through its qualifier
				if here && !def && pkgLevel && len(stack) > 1 {
					if sel, ok := stack[len(stack)-2].(*ast.SelectorExpr); ok && sel.Sel == id {
						if x, ok := sel.X.(*ast.Ident); ok && isPkgName(info.Uses[x]) {
							seen[k] = true
							edits[path] = append(edits[path], edit{off(fset, x.Pos()), k.off + len(id.Name), targetName + "." + name})
							needsImport[path] = true
						}
					}
				}
			default:
				seen[k] = true
				if sel, ok := stack[len(stack)-2].(*ast.SelectorExpr); ok && sel.Sel == id {
					if x, ok := sel.X.(*ast.Ident); ok && isPkgName(info.Uses[x]) {
						edits[path] = append(edits[path], edit{off(fset, x.Pos()), k.off + len(id.Name), targetName + "." + name})
						needsImport[path] = true
						return true
					}
				}
				if s := fi.pkg.Types.Scope().Innermost(id.Pos()); s != nil {
					if _, o := s.LookupParent(targetName, id.Pos()); o != nil && !isPkgName(o) {
						refusals = append(refusals, fmt.Sprintf("%s:%d: %s shadows the package %s here", rel(root, path), fset.Position(id.Pos()).Line, targetName, targetName))
					}
				}
				edits[path] = append(edits[path], edit{k.off, k.off + len(id.Name), targetName + "." + name})
				needsImport[path] = true
			}
			return true
		})
	}
	if len(refusals) > 0 {
		slices.Sort(refusals)
		return fmt.Errorf("refused:\n  %s", strings.Join(slices.Compact(refusals), "\n  "))
	}

	// Comments that name an exported name by its old name. A name with no
	// capital letter is an English word in prose too, so it stays.
	for k, n := range newName {
		o, ok := exportNeeded[k]
		if !ok {
			continue
		}
		old := o.Name()
		if strings.ToLower(old) == old {
			continue
		}
		re := regexp.MustCompile(`\b` + regexp.QuoteMeta(old) + `\b`)
		for path, fi := range files {
			for _, cg := range fi.syn.Comments {
				for _, c := range cg.List {
					for _, m := range re.FindAllStringIndex(c.Text, -1) {
						at := off(fset, c.Pos()) + m[0]
						if !seen[key{path, at}] {
							seen[key{path, at}] = true
							edits[path] = append(edits[path], edit{at, at + len(old), n})
						}
					}
				}
			}
		}
	}

	// Write.
	out := map[string][]byte{}
	read := func(p string) []byte {
		if b, ok := out[p]; ok {
			return b
		}
		b, err := os.ReadFile(p)
		if err != nil {
			return nil
		}
		return b
	}
	apply := func(src []byte, es []edit, start, end int) []byte {
		var b bytes.Buffer
		at := start
		slices.SortFunc(es, func(a, b edit) int { return a.start - b.start })
		for _, e := range es {
			if e.start < start || e.end > end {
				continue
			}
			b.Write(src[at:e.start])
			b.WriteString(e.text)
			at = e.end
		}
		b.Write(src[at:end])
		return b.Bytes()
	}
	targetAbs := filepath.Join(root, targetDir)
	var removed []string
	// declarations: their text into dest, cut out of their file
	destText := map[string]*bytes.Buffer{}
	destImports := map[string]map[string]string{}
	cut := map[string][]edit{}
	for _, s := range spans {
		src, _ := os.ReadFile(s.file)
		text := apply(src, edits[s.file], s.start, s.end)
		d := filepath.Join(targetAbs, s.dest)
		if destText[d] == nil {
			destText[d] = &bytes.Buffer{}
			destImports[d] = map[string]string{}
		}
		if s.group {
			fmt.Fprintf(destText[d], "\n%s %s\n", s.tok, text)
		} else {
			fmt.Fprintf(destText[d], "\n%s\n", text)
		}
		fi := files[s.file]
		ast.Inspect(fi.syn, func(n ast.Node) bool {
			if id, ok := n.(*ast.Ident); ok {
				if o := off(fset, id.Pos()); o >= s.start && o < s.end {
					if pn, ok := fi.pkg.TypesInfo.Uses[id].(*types.PkgName); ok {
						destImports[d][pn.Imported().Path()] = pn.Name()
					}
				}
			}
			return true
		})
		end := s.end
		for end < len(src) && src[end] == '\n' {
			end++
		}
		cut[s.file] = append(cut[s.file], edit{s.start, end, ""})
	}
	for path, es := range edits {
		if movedFile[path] {
			continue
		}
		src := read(path)
		var keep []edit
		for _, e := range es {
			if !slices.ContainsFunc(cut[path], func(c edit) bool { return e.start >= c.start && e.end <= c.end }) {
				keep = append(keep, e)
			}
		}
		out[path] = apply(src, append(keep, cut[path]...), 0, len(src))
	}
	for path, cs := range cut {
		if _, ok := out[path]; !ok {
			src := read(path)
			out[path] = apply(src, cs, 0, len(src))
		}
	}
	for _, path := range wholeFiles {
		src, _ := os.ReadFile(path)
		fi := files[path]
		es := slices.Clone(edits[path])
		newPkg := targetName
		if fi.syn.Name.Name == srcName+"_test" {
			newPkg = targetName + "_test"
		}
		es = append(es, edit{off(fset, fi.syn.Name.Pos()), off(fset, fi.syn.Name.End()), newPkg})
		base := strings.TrimPrefix(filepath.Base(path), targetName+"_")
		dst := filepath.Join(targetAbs, base)
		if _, err := os.Stat(dst); err == nil {
			return fmt.Errorf("%s exists", dst)
		}
		out[dst] = apply(src, es, 0, len(src))
		if newPkg == targetName+"_test" {
			needsImport[dst] = true
		}
		removed = append(removed, path)
	}
	for d, b := range destText {
		existing := read(d)
		if existing == nil {
			existing = []byte("package " + targetName + "\n")
		}
		out[d] = append(existing, b.Bytes()...)
		for p, name := range destImports[d] {
			_ = name
			needsImport[d+"\x00"+p] = true
		}
	}

	// Imports and format.
	for path, src := range out {
		f, err := parser.ParseFile(fset, path, src, parser.ParseComments)
		if err != nil {
			return fmt.Errorf("%s: %w\n%s", path, err, src)
		}
		inTarget := filepath.Dir(path) == targetAbs && f.Name.Name == targetName
		if needsImport[path] && !inTarget {
			astutil.AddImport(fset, f, targetPath)
		}
		for k := range needsImport {
			if p, imp, ok := strings.Cut(k, "\x00"); ok && p == path {
				if n := destImports[p][imp]; n != filepath.Base(imp) {
					astutil.AddNamedImport(fset, f, n, imp)
				} else {
					astutil.AddImport(fset, f, imp)
				}
			}
		}
		// Moved code that named the target by its package now sits in it.
		if inTarget {
			for _, imp := range f.Imports {
				if strings.Trim(imp.Path.Value, `"`) != targetPath {
					continue
				}
				self := targetName
				if imp.Name != nil {
					self = imp.Name.Name
				}
				astutil.Apply(f, func(c *astutil.Cursor) bool {
					if sel, ok := c.Node().(*ast.SelectorExpr); ok {
						if x, ok := sel.X.(*ast.Ident); ok && x.Name == self && x.Obj == nil {
							c.Replace(sel.Sel)
						}
					}
					return true
				}, nil)
				astutil.DeleteImport(fset, f, targetPath)
			}
		}
		used := map[string]bool{}
		ast.Inspect(f, func(n ast.Node) bool {
			if sel, ok := n.(*ast.SelectorExpr); ok {
				if x, ok := sel.X.(*ast.Ident); ok {
					used[x.Name] = true
				}
			}
			return true
		})
		var unused []string
		for _, imp := range f.Imports {
			ip := strings.Trim(imp.Path.Value, `"`)
			name := pkgNames[ip]
			if imp.Name != nil {
				name = imp.Name.Name
			}
			if name == "" || name == "_" || name == "." {
				continue
			}
			if !used[name] {
				unused = append(unused, ip)
			}
		}
		for _, ip := range unused {
			astutil.DeleteImport(fset, f, ip)
		}
		if len(f.Decls) == 0 || len(f.Decls) == len(f.Imports) && allImports(f) {
			if _, cutHere := cut[path]; cutHere {
				removed = append(removed, path)
				delete(out, path)
				continue
			}
		}
		var b bytes.Buffer
		if err := format.Node(&b, fset, f); err != nil {
			return err
		}
		res, err := imports.Process(path, b.Bytes(), &imports.Options{Comments: true, TabIndent: true, TabWidth: 8, FormatOnly: true})
		if err != nil {
			return err
		}
		out[path] = res
	}
	if err := os.MkdirAll(targetAbs, 0o755); err != nil {
		return err
	}
	for path, b := range out {
		if err := os.WriteFile(path, b, 0o644); err != nil {
			return err
		}
	}
	for _, p := range removed {
		if err := os.Remove(p); err != nil {
			return err
		}
	}
	names := []string{}
	for k, n := range newName {
		if o, ok := exportNeeded[k]; ok {
			names = append(names, fmt.Sprintf("%s -> %s (%s)", o.Name(), n, rel(root, k.file)))
		}
	}
	slices.Sort(names)
	fmt.Printf("moved %d files and %d declarations to %s; %d files changed; exported: %s\n", len(wholeFiles), len(spans), targetDir, len(out), strings.Join(names, ", "))
	return nil
}

func allImports(f *ast.File) bool {
	for _, d := range f.Decls {
		if g, ok := d.(*ast.GenDecl); !ok || g.Tok != token.IMPORT {
			return false
		}
	}
	return true
}

func declFiles(ds []declItem) []string {
	var fs []string
	for _, d := range ds {
		fs = append(fs, d.file)
	}
	return fs
}

func off(fset *token.FileSet, p token.Pos) int { return fset.Position(p).Offset }

func docOr(doc *ast.CommentGroup, p token.Pos) token.Pos {
	if doc != nil {
		return doc.Pos()
	}
	return p
}

func namedOf(t types.Type) *types.Named {
	if p, ok := t.(*types.Pointer); ok {
		t = p.Elem()
	}
	n, _ := types.Unalias(t).(*types.Named)
	return n
}

func isPkgName(o types.Object) bool { _, ok := o.(*types.PkgName); return ok }

func isMethod(o types.Object) bool {
	f, ok := o.(*types.Func)
	return ok && f.Signature().Recv() != nil
}

func fieldOrMethodClash(o types.Object, n string) bool {
	var t types.Type
	if f, ok := o.(*types.Func); ok {
		t = f.Signature().Recv().Type()
	} else {
		return false // a field: its struct is checked by the compiler after the move
	}
	obj, _, _ := types.LookupFieldOrMethod(t, true, o.Pkg(), n)
	return obj != nil
}

func rel(root, p string) string {
	if r, err := filepath.Rel(root, p); err == nil {
		return r
	}
	return p
}
