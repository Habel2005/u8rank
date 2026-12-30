package u8rank

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"hash/crc32"
	"io"
	"math/big"
	"math/rand"
	"os"
	"strings"
	"testing"
)

func check(t *testing.T, p string, d []byte) string {
	t.Helper()
	s, e := Encode(d, p)
	if e != nil {
		t.Fatal(e)
	}
	n, _ := EstimateEncodedSize(int64(len(d)), p)
	if int64(len(s)) != n {
		t.Fatalf("size %d != %d", len(s), n)
	}
	v, e := Decode(s, DefaultLimit)
	if e != nil || !bytes.Equal(d, v) {
		t.Fatalf("%s %d: decode %v", p, len(d), e)
	}
	again, e := Encode(v, p)
	if e != nil || s != again {
		t.Fatal("noncanonical")
	}
	return s
}

func TestVectors(t *testing.T) {
	var rows []struct{ Profile, Hex, Text string }
	f, e := os.ReadFile("tests/vectors/v1.json")
	if e != nil || json.Unmarshal(f, &rows) != nil || len(rows) != 51 {
		t.Fatal("vectors")
	}
	for _, row := range rows {
		d, e := hex.DecodeString(row.Hex)
		if e != nil || check(t, row.Profile, d) != row.Text {
			t.Fatal(row)
		}
	}
}
func TestBlocks(t *testing.T) {
	rng := rand.New(rand.NewSource(933))
	for _, p := range []string{"C", "A", "W"} {
		b := books[p]
		if b.tail[b.k] != b.m {
			t.Fatal("full cost")
		}
		for i := 0; i < 65536; i++ {
			if i < 256 {
				check(t, p, []byte{byte(i)})
			}
			check(t, p, []byte{byte(i >> 8), byte(i)})
		}
		for n := 0; n <= b.k*4+1; n++ {
			d := make([]byte, n)
			check(t, p, d)
			check(t, p, bytes.Repeat([]byte{255}, n))
			rng.Read(d)
			check(t, p, d)
		}
		d := make([]byte, 2<<20+17)
		rng.Read(d)
		s := check(t, p, d)
		out, err := Decode(s, DefaultLimit)
		if err != nil {
			t.Fatal(err)
		}
		t.Logf("%s n=%d input=%x decoded=%x", p, len(d), sha256.Sum256(d), sha256.Sum256(out))
	}
}
func TestDivision(t *testing.T) {
	// Exercise exact multiples and both neighbours, including the rounding correction.
	for _, b := range books {
		for m := 0; m < b.m; m++ {
			unit := b.unit[m]
			v := toBig(&unit.value)
			count := len(b.narrow)
			if m+2 <= b.m {
				count = max(count, len(b.wide))
			}
			for q := 1; q <= count; q++ {
				for delta := -1; delta <= 1; delta++ {
					n := new(big.Int).Mul(v, big.NewInt(int64(q)))
					n.Add(n, big.NewInt(int64(delta)))
					var r number
					r.set(n.Bytes())
					got := unit.split(&r)
					want, rem := new(big.Int).QuoRem(n, v, new(big.Int))
					if got != want.Uint64() || toBig(&r).Cmp(rem) != 0 {
						t.Fatalf("m=%d q=%d delta=%d", m, q, delta)
					}
				}
			}
		}
	}
}

func toBig(x *number) *big.Int {
	v := new(big.Int)
	for i := len(x) - 1; i >= 0; i-- {
		v.Lsh(v, 64).Add(v, new(big.Int).SetUint64(x[i]))
	}
	return v
}

func TestReject(t *testing.T) {
	s := check(t, "C", []byte{0})
	for _, pair := range []struct {
		s string
		e error
	}{
		{"", ErrSize}, {s + "!", ErrSize}, {s[:20], ErrSize}, {"VR" + s[2:], ErrHeader},
		{"UR0" + s[3:], ErrHeader}, {"UR1Q" + s[4:], ErrProfile},
		{"UR1C0000000A:" + s[13:], ErrHeader}, {"UR1C000000+1:" + s[13:], ErrHeader},
		{"UR1Cffffffff:" + s[13:], ErrLimit}, {s[:12] + "." + s[13:], ErrHeader},
		{s[:13] + "~~" + s[15:], ErrRank}, {s[:13] + "! " + s[15:], ErrAlphabet},
		{s[:13] + "!\"" + s[15:], ErrAlphabet}, {s[:13] + "!\\" + s[15:], ErrAlphabet},
		{s[:13] + "\xc0\x80" + s[15:], ErrUTF8}, {s[:13] + "\xed\xa0" + s[15:], ErrUTF8},
		{s[:13] + "!\xc4" + s[15:], ErrUTF8}, {s[:13] + "!#" + s[15:], ErrChecksum},
		{s[:15] + "FFFFFFFF", ErrChecksum},
	} {
		if _, err := Decode(pair.s, DefaultLimit); !errors.Is(err, pair.e) {
			t.Fatalf("%q got %v expected %v", pair.s, err, pair.e)
		}
		if Verify(pair.s, DefaultLimit) == nil {
			t.Fatal("verified")
		}
	}
	for _, n := range []int64{-1, MaxLength + 1} {
		if _, err := EstimateEncodedSize(n, "C"); err != ErrLimit {
			t.Fatal("limit")
		}
	}
	if _, err := Decode(s, 0); err != ErrLimit {
		t.Fatal(err)
	}
	if _, err := Encode(nil, "?"); err != ErrProfile {
		t.Fatal(err)
	}
	if _, err := Capacity("?"); err != ErrProfile {
		t.Fatal(err)
	}
	cut := check(t, "C", make([]byte, 43))
	for _, bad := range []string{cut[:62] + "¢" + cut[64:], cut[:13] + "\xed\xa0\x80" + cut[16:]} {
		if Verify(bad, DefaultLimit) != ErrUTF8 {
			t.Fatal("scalar")
		}
	}
	for _, n := range []int64{0, 2} {
		if EncodeStream(io.Discard, strings.NewReader("x"), n, "C") != ErrSize {
			t.Fatal("input size")
		}
	}
	for _, bad := range []string{s[:len(s)-1], s + "x"} {
		if DecodeStream(io.Discard, strings.NewReader(bad), int64(len(s)), 1) != ErrSize {
			t.Fatal("frame size")
		}
	}
}

func TestMutations(t *testing.T) {
	rng := rand.New(rand.NewSource(1742))
	accepted := 0
	for i := 0; i < 30000; i++ {
		d := make([]byte, rng.Intn(160))
		rng.Read(d)
		p := string("ACW"[i%3])
		s, _ := Encode(d, p)
		raw := []byte(s)
		j := rng.Intn(len(raw))
		switch i % 5 {
		case 0:
			raw[j] ^= byte(1 + rng.Intn(255))
		case 1:
			raw = raw[:j]
		case 2:
			raw = append(raw, byte(j))
		case 3:
			rng.Read(raw)
		case 4: // change a full block, repairing the CRC only if the rank is admissible
			b := books[p]
			if len(d) >= b.k {
				raw[13+rng.Intn(b.m)] = byte(33 + rng.Intn(94))
				if b.rank(d[:b.k], raw[13:13+b.m]) == nil {
					copy(raw[len(raw)-8:], fmt.Sprintf("%08x", crc32.ChecksumIEEE(d)))
				}
			} else {
				raw[j] ^= 1
			}
		}
		mutated := string(raw)
		v, err := Decode(mutated, 2048)
		if err == nil {
			accepted++
			if check(t, string(raw[3]), v) != mutated {
				t.Fatalf("seed 1742 case %d", i)
			}
		}
	}
	t.Logf("seed=1742 cases=30000 accepted_canonical=%d rejected=%d", accepted, 30000-accepted)
}
func FuzzDecode(f *testing.F) {
	for _, p := range []string{"C", "A", "W"} {
		s, _ := Encode(bytes.Repeat([]byte("test"), 24), p)
		f.Add(s)
	}
	f.Fuzz(func(t *testing.T, s string) {
		v, e := Decode(s, 4096)
		if e == nil && check(t, s[3:4], v) != s {
			t.Fatal("noncanonical")
		}
	})
}
