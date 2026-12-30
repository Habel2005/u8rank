// Benchmark process for one fixture. All file I/O and JSON work is untimed.
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"fmt"
	ur "github.com/Habel2005/u8rank"
	"os"
	"path/filepath"
	"time"
)

func must(err error) {
	if err != nil {
		panic(err)
	}
}

func measure[T any](loops int, fn func() (T, error)) (T, []float64) {
	result, e := fn()
	must(e)
	samples := make([]float64, 5)
	for i := range samples {
		start := time.Now()
		for j := 0; j < loops; j++ {
			result, e = fn()
			must(e)
		}
		samples[i] = float64(time.Since(start).Nanoseconds()) / float64(loops)
	}
	return result, samples
}

func main() {
	d, e := os.ReadFile(os.Args[1])
	must(e)
	results := map[string]any{}
	for _, p := range []string{"C", "A", "W", "base64"} {
		if len(os.Args) > 3 && p != os.Args[3] {
			continue
		}
		loops := max(1, (2048+max(len(d), 1)-1)/max(len(d), 1))
		if p != "base64" {
			loops = min(loops, 64)
		}
		encode := func() (string, error) {
			if p == "base64" {
				return base64.StdEncoding.EncodeToString(d), nil
			}
			return ur.Encode(d, p)
		}
		decode := func(s string) ([]byte, error) {
			if p == "base64" {
				return base64.StdEncoding.DecodeString(s)
			}
			return ur.Decode(s, ur.DefaultLimit)
		}
		s, enc := measure(loops, encode)
		raw, dec := measure(loops, func() ([]byte, error) { return decode(s) })
		if !bytes.Equal(d, raw) {
			panic("roundtrip")
		}
		var plain bytes.Buffer
		encoder := json.NewEncoder(&plain)
		encoder.SetEscapeHTML(false)
		must(encoder.Encode(s))
		normal, e := json.Marshal(s)
		must(e)
		for _, wire := range [][]byte{normal, plain.Bytes()} {
			var parsed string
			must(json.Unmarshal(wire, &parsed))
			recovered, err := decode(parsed)
			if err != nil || !bytes.Equal(d, recovered) {
				panic("json")
			}
		}
		estimates := int64(len(s))
		if p != "base64" {
			estimates, e = ur.EstimateEncodedSize(int64(len(d)), p)
			must(e)
		}
		if estimates != int64(len(s)) || plain.Len() != len(s)+3 {
			panic("size")
		}
		must(os.WriteFile(filepath.Join(os.Args[2], p), []byte(s), 0600))
		results[p] = map[string]any{"enc": enc, "dec": dec, "loops": loops, "json": plain.Len() - 1,
			"go_default": len(normal), "hash": fmt.Sprintf("%x", sha256.Sum256(raw))}
	}
	must(json.NewEncoder(os.Stdout).Encode(results))
}
