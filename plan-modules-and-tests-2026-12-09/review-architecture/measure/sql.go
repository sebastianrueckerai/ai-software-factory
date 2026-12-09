package main

import (
	"fmt"
	"go/ast"
	"go/token"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"

	"golang.org/x/tools/go/packages"
)

var (
	sqlWrite = regexp.MustCompile(`(?i)\b(INSERT\s+INTO|UPDATE|DELETE\s+FROM)\s+([a-z_][a-z0-9_]*)`)
	sqlRead  = regexp.MustCompile(`(?i)\b(FROM|JOIN)\s+([a-z_][a-z0-9_]*)`)
)

// writeSQL records, per function, the tables its string literals read or
// write. tables is the set of table names the migrations create.
func writeSQL(dir, out string, pkgs map[string]*packages.Package, tables map[string]bool) {
	f, _ := os.Create(filepath.Join(out, "sql.tsv"))
	defer f.Close()
	fmt.Fprintln(f, "pkg\tfile\ttest\trecv\tfunc\ttable\tmode\tcount")
	for _, p := range pkgs {
		if !strings.HasPrefix(p.PkgPath, mod) {
			continue
		}
		for _, file := range p.Syntax {
			fn, _ := filepath.Rel(dir, p.Fset.Position(file.Pos()).Filename)
			for _, d := range file.Decls {
				recv, name := "", "(package)"
				if fd, ok := d.(*ast.FuncDecl); ok {
					name = fd.Name.Name
					if fd.Recv != nil && len(fd.Recv.List) > 0 {
						t := fd.Recv.List[0].Type
						if s, ok := t.(*ast.StarExpr); ok {
							t = s.X
						}
						if id, ok := t.(*ast.Ident); ok {
							recv = id.Name
						}
					}
				}
				counts := map[[2]string]int{}
				ast.Inspect(d, func(n ast.Node) bool {
					bl, ok := n.(*ast.BasicLit)
					if !ok || bl.Kind != token.STRING {
						return true
					}
					s, err := strconv.Unquote(bl.Value)
					if err != nil {
						return true
					}
					wrote := map[string]bool{}
					for _, m := range sqlWrite.FindAllStringSubmatch(s, -1) {
						t := strings.ToLower(m[2])
						if tables[t] {
							counts[[2]string{t, "w"}]++
							wrote[t] = true
						}
					}
					for _, m := range sqlRead.FindAllStringSubmatch(s, -1) {
						t := strings.ToLower(m[2])
						if tables[t] {
							// DELETE FROM t is counted as a write above
							if wrote[t] && strings.Contains(strings.ToUpper(s), "DELETE") && !strings.Contains(strings.ToUpper(s), "SELECT") {
								continue
							}
							counts[[2]string{t, "r"}]++
						}
					}
					return true
				})
				for k, c := range counts {
					fmt.Fprintf(f, "%s\t%s\t%v\t%s\t%s\t%s\t%s\t%d\n", short(p.PkgPath), fn, strings.HasSuffix(fn, "_test.go"), recv, name, k[0], k[1], c)
				}
			}
		}
	}
}

func loadTables(dir string) map[string]bool {
	re := regexp.MustCompile(`(?i)create\s+table\s+(if\s+not\s+exists\s+)?([a-z_][a-z0-9_]*)`)
	t := map[string]bool{}
	filepath.Walk(filepath.Join(dir, "internal/schema/migrations"), func(path string, info os.FileInfo, err error) error {
		if err == nil && strings.HasSuffix(path, ".sql") {
			b, _ := os.ReadFile(path)
			for _, m := range re.FindAllStringSubmatch(string(b), -1) {
				t[strings.ToLower(m[2])] = true
			}
		}
		return nil
	})
	return t
}
