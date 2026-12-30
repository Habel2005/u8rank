package u8rank

import (
	_ "embed"
	"encoding/json"
	"math/big"
	"math/bits"
	"unicode/utf8"
)

//go:embed alphabets/v1.json
var manifest []byte

// All v1 counts fit in 337 bits. No heap-based arithmetic in the block loop.
type number [6]uint64

func (x *number) set(b []byte) {
	*x = number{}
	for i, v := range b {
		bit := (len(b) - 1 - i) * 8
		x[bit/64] |= uint64(v) << (bit % 64)
	}
}

func (x *number) fits(n int) bool {
	if x[n/8]>>(8*(n%8)) != 0 {
		return false
	}
	for _, v := range x[n/8+1:] {
		if v != 0 {
			return false
		}
	}
	return true
}

func (x *number) atLeast(y *number) bool {
	for i := len(x) - 1; i >= 0; i-- {
		if x[i] != y[i] {
			return x[i] > y[i]
		}
	}
	return true
}

func (x *number) add(y *number) {
	carry := uint64(0)
	for i := range x {
		x[i], carry = bits.Add64(x[i], y[i], carry)
	}
}

func (x *number) sub(y *number) {
	borrow := uint64(0)
	for i := range x {
		x[i], borrow = bits.Sub64(x[i], y[i], borrow)
	}
}

func (x *number) addProduct(y *number, q uint64) {
	carry := uint64(0)
	for i := range x {
		hi, lo := bits.Mul64(y[i], q)
		lo, c := bits.Add64(lo, carry, 0)
		s, overflow := bits.Add64(x[i], lo, 0)
		x[i] = s
		carry = hi + c + overflow
	}
}

type divisor struct {
	value number
	word  int
	shift uint
	top   uint64
}

func (d *divisor) leading(x *number) uint64 {
	v := x[d.word] >> d.shift
	if d.word+1 < len(x) {
		v |= x[d.word+1] << (64 - d.shift)
	}
	return v
}

// floor(r/2^s) / floor(d/2^s) overestimates the quotient by at most one.
// The divisor keeps 48 bits, and the true quotient is below 1888.
func (d *divisor) split(r *number) uint64 {
	q := d.leading(r) / d.top
	var carry, borrow uint64
	for i := range r {
		hi, lo := bits.Mul64(d.value[i], q)
		lo, c := bits.Add64(lo, carry, 0)
		r[i], borrow = bits.Sub64(r[i], lo, borrow)
		carry = hi + c
	}
	if borrow != 0 {
		r.add(&d.value)
		q--
	}
	return q
}

type book struct {
	k, m         int
	narrow, wide []rune
	lookup       [2048]int16
	unit         [51]divisor
	boundary     [51]number
	tail         [43]int
}

func newBook(narrow, wide []rune, m int) *book {
	b := &book{m: m, narrow: narrow, wide: wide}
	for _, group := range [][]rune{narrow, wide} {
		for i, ch := range group {
			b.lookup[ch] = int16(i + 1)
		}
	}
	counts := []*big.Int{big.NewInt(1)}
	for i := 1; i <= m; i++ {
		c := new(big.Int).Mul(counts[i-1], big.NewInt(int64(len(narrow))))
		b.boundary[i].set(c.Bytes())
		if i > 1 {
			c.Add(c, new(big.Int).Mul(counts[i-2], big.NewInt(int64(len(wide)))))
		}
		counts = append(counts, c)
	}
	b.k = (counts[m].BitLen() - 1) / 8
	for i, c := range counts {
		unit := &b.unit[i]
		unit.value.set(c.Bytes())
		s := max(c.BitLen()-48, 0)
		unit.word = s / 64
		unit.shift = uint(s % 64)
		unit.top = unit.leading(&unit.value)
		k := (c.BitLen() - 1) / 8
		if k > 0 && b.tail[k] == 0 {
			b.tail[k] = i
		}
	}
	return b
}

var books = func() map[string]*book {
	var a struct{ ASCII, Curated, Wide []rune }
	if err := json.Unmarshal(manifest, &a); err != nil {
		panic(err)
	} // compile-time asset
	return map[string]*book{
		"C": newBook(a.ASCII, a.Curated, 50),
		"W": newBook(a.ASCII, a.Wide, 32),
		"A": newBook(a.ASCII, nil, 27),
	}
}()

func (b *book) unrank(dst, src []byte) {
	var r number
	r.set(src)
	for m := len(dst); m > 0; {
		if r.atLeast(&b.boundary[m]) {
			r.sub(&b.boundary[m])
			m -= 2
			utf8.EncodeRune(dst, b.wide[b.unit[m].split(&r)])
			dst = dst[2:]
		} else {
			m--
			dst[0] = byte(b.narrow[b.unit[m].split(&r)])
			dst = dst[1:]
		}
	}
}

func (b *book) rank(dst, src []byte) error {
	var r number
	for m := len(src); m > 0; {
		ch, w := utf8.DecodeRune(src)
		if ch == utf8.RuneError {
			return ErrUTF8
		}
		if ch >= 2048 || b.lookup[ch] == 0 {
			return ErrAlphabet
		}
		if w == 2 {
			r.add(&b.boundary[m])
		}
		m -= w
		r.addProduct(&b.unit[m].value, uint64(b.lookup[ch]-1))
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
