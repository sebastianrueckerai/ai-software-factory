// cmrefs dumps the references internal/codemap resolves, one line each:
// from path, from qual, from test, to path, to qual, to test, byName.
// Built inside a scratch copy of the code repository (it imports an internal package).
package main

import (
	"bufio"
	"context"
	"fmt"
	"os"

	"github.com/sebastianrueckerai/ai-software-factory-code/internal/codemap"
)

func q(d *codemap.Decl) string {
	if d.Recv != "" {
		return d.Recv + "." + d.Name
	}
	return d.Name
}

func main() {
	ctx := context.Background()
	x := codemap.Build(ctx, codemap.Dir(ctx, os.Args[1]))
	w := bufio.NewWriter(os.Stdout)
	defer w.Flush()
	for _, r := range x.Refs() {
		fmt.Fprintf(w, "%s\t%s\t%v\t%s\t%s\t%v\t%s\t%v\n", r.From.Path, q(r.From), r.From.Test, r.To.Path, q(r.To), r.To.Test, r.To.Kind, r.ByName)
	}
}
