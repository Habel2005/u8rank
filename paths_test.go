package u8rank

import (
	"bytes"
	"math/big"
	"math/rand"
	"testing"
	"unicode/utf8"
)

// Experimental implementations used only for differential tests and benchmarks.
type alternatives struct {
	b            *book
	units, spans [51]*big.Int
	ascii        [51][92]number
}

func variants(b *book) *alternatives {
	v := &alternatives{b: b}
	for i := 0; i <= b.m; i++ {
		v.units[i] = toBig(&b.unit[i].value)
		v.spans[i] = toBig(&b.boundary[i])
		for j := range b.narrow {
			v.ascii[i][j].addProduct(&b.unit[i].value, uint64(j))
		}
	}
	return v
}

func (v *alternatives) bigEncode(dst, src []byte) {
	var r, q big.Int
	r.SetBytes(src)
	for m := len(dst); m > 0; {
		group := v.b.narrow
		if r.Cmp(v.spans[m]) >= 0 {
			group = v.b.wide
			r.Sub(&r, v.spans[m])
			m--
		}
		m--
		q.QuoRem(&r, v.units[m], &r)
		w := utf8.EncodeRune(dst, group[q.Uint64()])
		dst = dst[w:]
	}
}

func (v *alternatives) bigDecode(dst, src []byte) error {
	var r, factor big.Int
	for m := len(src); m > 0; {
		ch, w := utf8.DecodeRune(src)
		if ch >= 2048 || v.b.lookup[ch] == 0 {
			return ErrAlphabet
		}
		if w == 2 {
			r.Add(&r, v.spans[m])
		}
		m -= w
		factor.SetInt64(int64(v.b.lookup[ch] - 1))
		r.Add(&r, factor.Mul(&factor, v.units[m]))
		src = src[w:]
	}
	if r.BitLen() > 8*len(dst) {
		return ErrRank
	}
	r.FillBytes(dst)
	return nil
}

func (v *alternatives) tableDecode(dst, src []byte) error {
	var r number
	for m := len(src); m > 0; {
		ch, w := utf8.DecodeRune(src)
		if ch >= 2048 || v.b.lookup[ch] == 0 {
			return ErrAlphabet
		}
		i := v.b.lookup[ch] - 1
		if w == 2 {
			r.add(&v.b.boundary[m])
			r.addProduct(&v.b.unit[m-2].value, uint64(i))
		} else {
			r.add(&v.ascii[m-1][i])
		}
		m -= w
		src = src[w:]
	}
	if !r.fits(len(dst)) {
		return ErrRank
	}
	for i := range dst {
		bit := (len(dst) - 1 - i) * 8
		dst[i] = byte(r[bit/64] >> (bit % 64))
	}
	return nil
}

func TestAlternatives(t *testing.T) {
	rng := rand.New(rand.NewSource(7181))
	for _, b := range books {
		v := variants(b)
		for i := 0; i < 12000; i++ {
			k := 1 + i%b.k
			src := make([]byte, k)
			rng.Read(src)
			want, got := make([]byte, b.tail[k]), make([]byte, b.tail[k])
			v.bigEncode(want, src)
			b.unrank(got, src)
			if !bytes.Equal(want, got) {
				t.Fatal(i)
			}
			for _, decode := range []func([]byte, []byte) error{b.rank, v.bigDecode, v.tableDecode} {
				recovered := make([]byte, k)
				if decode(recovered, got) != nil || !bytes.Equal(recovered, src) {
					t.Fatal(i)
				}
			}
		}
	}
}

func BenchmarkPaths(t *testing.B) {
	b := books["C"]
	v := variants(b)
	const blocks = 4096
	d, s := make([]byte, blocks*b.k), make([]byte, blocks*b.m)
	rand.New(rand.NewSource(7181)).Read(d)
	for i := 0; i < blocks; i++ {
		b.unrank(s[i*b.m:(i+1)*b.m], d[i*b.k:(i+1)*b.k])
	}
	for _, trial := range []struct {
		name   string
		encode func([]byte, []byte)
		decode func([]byte, []byte) error
	}{
		{"bigEncode", v.bigEncode, nil}, {"fixedEncode", b.unrank, nil},
		{"bigDecode", nil, v.bigDecode}, {"fixedDecode", nil, b.rank}, {"tableDecode", nil, v.tableDecode},
	} {
		t.Run(trial.name, func(t *testing.B) {
			t.SetBytes(int64(len(d)))
			t.ReportAllocs()
			for n := 0; n < t.N; n++ {
				for i := 0; i < blocks; i++ {
					raw, wire := d[i*b.k:(i+1)*b.k], s[i*b.m:(i+1)*b.m]
					if trial.encode != nil {
						trial.encode(wire, raw)
					} else if trial.decode(raw, wire) != nil {
						t.Fatal("rank")
					}
				}
			}
		})
	}
}
