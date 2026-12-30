package main

import (
	"bytes"
	"encoding/base64"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"slices"
	"strings"
	"time"

	ur "github.com/Habel2005/u8rank"
)

const usage = `Usage: u8rank encode|decode|inspect|verify|compare|benchmark [INPUT|-] [-o PATH] [--profile C|W|A] [--limit BYTES]
       u8rank capacity [--profile C|W|A] [--size BYTES]
INPUT defaults to stdin. Use --input PATH or --dataset PATH for a named file.
Only encode/decode accept -o. Files are created exclusively. No newline is added.
The default input or decoded byte limit is 16777216. Profiles are read from frames on decode.`

func output(path string, data []byte) error {
	if path == "-" {
		_, e := os.Stdout.Write(data)
		return e
	}
	f, e := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if e != nil {
		return e
	}
	_, writeErr := f.Write(data)
	return errors.Join(writeErr, f.Close())
}

func run(args []string) error {
	if len(args) == 0 {
		return errors.New(usage)
	}
	op := args[0]
	args = args[1:]
	switch op {
	case "help", "--help", "-h":
		fmt.Println(usage)
		return nil
	case "capacity", "compare", "benchmark", "encode", "decode", "inspect", "verify":
	default:
		return errors.New(usage)
	}
	fs := flag.NewFlagSet(op, flag.ContinueOnError)
	fs.Usage = func() { fmt.Fprintln(os.Stderr, usage) }
	var path string
	if len(args) > 0 && (args[0] == "-" || !strings.HasPrefix(args[0], "-")) {
		path = args[0]
		args = args[1:]
	}
	out := fs.String("o", "-", "destination")
	p := fs.String("profile", "C", "profile")
	limit := fs.Int64("limit", ur.DefaultLimit, "max binary bytes")
	size := fs.Int64("size", 0, "estimate for length")
	input := fs.String("input", "", "file")
	dataset := fs.String("dataset", "", "file")
	if err := fs.Parse(args); err != nil {
		return err
	}
	for _, v := range append(fs.Args(), *input, *dataset) {
		if v == "" {
			continue
		}
		if path != "" {
			return errors.New("expected one input")
		}
		path = v
	}
	if *out != "-" && op != "encode" && op != "decode" {
		return errors.New("unexpected output path")
	}
	if *limit < 0 || *limit > ur.MaxLength {
		return ur.ErrLimit
	}
	params, e := ur.Capacity(*p)
	if e != nil {
		return e
	}
	printJSON := json.NewEncoder(os.Stdout).Encode
	if op == "capacity" {
		if path != "" {
			return errors.New("use --size for capacity")
		}
		total, err := ur.EstimateEncodedSize(*size, *p)
		if err != nil {
			return err
		}
		return printJSON(map[string]any{"profile": *p, "block": params, "input": *size, "frame": total})
	}
	var src io.Reader = os.Stdin
	if path != "" && path != "-" {
		file, err := os.Open(path)
		if err != nil {
			return err
		}
		defer file.Close()
		src = file
	}
	cap := *limit
	if op == "decode" || op == "inspect" || op == "verify" {
		cap = 21 + 2*cap
	}
	data, e := io.ReadAll(io.LimitReader(src, cap+1))
	if e != nil {
		return e
	}
	if int64(len(data)) > cap {
		return ur.ErrLimit
	}
	switch op {
	case "encode":
		s, err := ur.Encode(data, *p)
		if err != nil {
			return err
		}
		return output(*out, []byte(s))
	case "decode":
		raw, err := ur.Decode(string(data), *limit)
		if err != nil {
			return err
		}
		return output(*out, raw)
	case "inspect":
		h, err := ur.InspectHeader(string(data), *limit)
		if err != nil {
			return err
		}
		return printJSON(h)
	case "verify":
		if err := ur.Verify(string(data), *limit); err != nil {
			return err
		}
		fmt.Println("OK")
		return nil
	case "compare":
		sizes := map[string]int{"binary": len(data), "base64": base64.StdEncoding.EncodedLen(len(data)), "hex": 2 * len(data)}
		for _, profile := range []string{"A", "C", "W"} {
			s, err := ur.Encode(data, profile)
			if err != nil {
				return err
			}
			sizes[profile] = len(s)
		}
		return printJSON(sizes)
	}
	var enc, dec []int64
	for i := 0; i < 6; i++ {
		start := time.Now()
		s, err := ur.Encode(data, *p)
		if err != nil {
			return err
		}
		mid := time.Now()
		raw, err := ur.Decode(s, *limit)
		stop := time.Now()
		if err != nil || !bytes.Equal(raw, data) {
			return errors.New("round trip failed")
		}
		if i > 0 {
			enc = append(enc, mid.Sub(start).Nanoseconds())
			dec = append(dec, stop.Sub(mid).Nanoseconds())
		}
	}
	slices.Sort(enc)
	slices.Sort(dec)
	return printJSON(map[string]any{"input": len(data), "profile": *p, "encode_median_ns": enc[2], "decode_median_ns": dec[2]})
}

func main() {
	if err := run(os.Args[1:]); err != nil {
		if errors.Is(err, flag.ErrHelp) {
			return
		}
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
