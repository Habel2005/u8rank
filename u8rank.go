// Package u8rank implements UR1 binary-to-text frames for exact UTF-8 channels.
package u8rank

import (
	"bufio"
	"bytes"
	"errors"
	"fmt"
	"hash/crc32"
	"io"
	"strings"
)

const (
	DefaultLimit   int64 = 16 << 20
	MaxLength      int64 = 1<<32 - 1
	DefaultProfile       = "C"
)

var (
	ErrLimit    = errors.New("u8rank: length exceeds limit")
	ErrSize     = errors.New("u8rank: wrong frame or stream size")
	ErrHeader   = errors.New("u8rank: invalid magic, version or header")
	ErrProfile  = errors.New("u8rank: unknown profile")
	ErrUTF8     = errors.New("u8rank: invalid UTF-8 or split scalar")
	ErrAlphabet = errors.New("u8rank: forbidden character")
	ErrRank     = errors.New("u8rank: unused rank")
	ErrChecksum = errors.New("u8rank: invalid CRC-32")
)

// Header contains structural metadata. Use Verify to validate the content.
type Header struct {
	Profile      string
	Length, Size int64
	CRC          string
}

type Parameters struct {
	Input, Output, ASCII, TwoByte int
}

// Capacity returns full-block sizes and alphabet counts.
func Capacity(profile string) (Parameters, error) {
	b := books[profile]
	if b == nil {
		return Parameters{}, ErrProfile
	}
	return Parameters{b.k, b.m, len(b.narrow), len(b.wide)}, nil
}

// EstimateEncodedSize includes the 13-byte header, minimal tail and 8-byte CRC.
func EstimateEncodedSize(n int64, profile string) (int64, error) {
	b := books[profile]
	if b == nil {
		return 0, ErrProfile
	}
	if n < 0 || n > MaxLength {
		return 0, ErrLimit
	}
	return 21 + n/int64(b.k)*int64(b.m) + int64(b.tail[n%int64(b.k)]), nil
}

func parseHex(s string) (uint32, bool) {
	var n uint32
	for i := 0; i < len(s); i++ {
		ch := s[i]
		n <<= 4
		switch {
		case ch >= '0' && ch <= '9':
			n |= uint32(ch - '0')
		case ch >= 'a' && ch <= 'f':
			n |= uint32(ch - 'a' + 10)
		default:
			return 0, false
		}
	}
	return n, true
}

func parse(head string, size, limit int64) (Header, error) {
	if len(head) != 13 || head[:3] != "UR1" || head[12] != ':' {
		return Header{}, ErrHeader
	}
	n, ok := parseHex(head[4:12])
	if !ok {
		return Header{}, ErrHeader
	}
	if int64(n) > limit || limit > MaxLength {
		return Header{}, ErrLimit
	}
	h := Header{Profile: strings.Clone(head[3:4]), Length: int64(n), Size: size}
	want, err := EstimateEncodedSize(h.Length, h.Profile)
	if err != nil {
		return Header{}, err
	}
	if size != want {
		return Header{}, ErrSize
	}
	return h, nil
}

func InspectHeader(s string, limit int64) (Header, error) {
	if len(s) < 21 {
		return Header{}, ErrSize
	}
	h, err := parse(s[:13], int64(len(s)), limit)
	if err != nil {
		return Header{}, err
	}
	h.CRC = strings.Clone(s[len(s)-8:])
	if _, ok := parseHex(h.CRC); !ok {
		return Header{}, ErrChecksum
	}
	return h, nil
}

// Encode returns a complete frame.
func Encode(data []byte, profile string) (string, error) {
	size, err := EstimateEncodedSize(int64(len(data)), profile)
	if err != nil {
		return "", err
	}
	if int64(int(size)) != size || int(size) < 0 {
		return "", ErrLimit
	}
	var out strings.Builder
	out.Grow(int(size))
	err = EncodeStream(&out, bytes.NewReader(data), int64(len(data)), profile)
	if err != nil {
		return "", err
	}
	return out.String(), nil
}

func Decode(s string, limit int64) ([]byte, error) {
	h, err := InspectHeader(s, limit)
	if err != nil {
		return nil, err
	}
	var out bytes.Buffer
	out.Grow(int(h.Length))
	if err = DecodeStream(&out, strings.NewReader(s), h.Size, limit); err != nil {
		return nil, err
	}
	return out.Bytes(), nil
}

func Verify(s string, limit int64) error {
	return DecodeStream(io.Discard, strings.NewReader(s), int64(len(s)), limit)
}

func exact(r io.Reader, p []byte) error {
	_, err := io.ReadFull(r, p)
	if err == io.EOF || err == io.ErrUnexpectedEOF {
		return ErrSize
	}
	return err
}

func end(r io.Reader) error {
	var one [1]byte
	_, err := io.ReadFull(r, one[:])
	if err == io.EOF {
		return nil
	}
	if err == nil {
		return ErrSize
	}
	return err
}

// EncodeStream consumes exactly n bytes followed by EOF. Discard output on error.
func EncodeStream(dst io.Writer, src io.Reader, n int64, profile string) error {
	if _, err := EstimateEncodedSize(n, profile); err != nil {
		return err
	}
	b := books[profile]
	r := bufio.NewReader(src)
	w := bufio.NewWriter(dst)
	if _, err := fmt.Fprintf(w, "UR1%s%08x:", profile, n); err != nil {
		return err
	}
	var raw [42]byte
	var wire [50]byte
	var crc uint32
	for n > 0 {
		k := int(min(int64(b.k), n))
		m := b.tail[k]
		if err := exact(r, raw[:k]); err != nil {
			return err
		}
		crc = crc32.Update(crc, crc32.IEEETable, raw[:k])
		b.unrank(wire[:m], raw[:k])
		if _, err := w.Write(wire[:m]); err != nil {
			return err
		}
		n -= int64(k)
	}
	if err := end(r); err != nil {
		return err
	}
	if _, err := fmt.Fprintf(w, "%08x", crc); err != nil {
		return err
	}
	return w.Flush()
}

// DecodeStream requires the full encoded byte size and EOF. Output is provisional
// until the function returns nil. Use a staging file for untrusted input.
func DecodeStream(dst io.Writer, src io.Reader, size, limit int64) error {
	if size < 21 {
		return ErrSize
	}
	r := bufio.NewReader(src)
	var wire [50]byte
	if err := exact(r, wire[:13]); err != nil {
		return err
	}
	h, err := parse(string(wire[:13]), size, limit)
	if err != nil {
		return err
	}
	b := books[h.Profile]
	w := bufio.NewWriter(dst)
	var raw [42]byte
	var crc uint32
	for n := h.Length; n > 0; {
		k := int(min(int64(b.k), n))
		m := b.tail[k]
		if err := exact(r, wire[:m]); err != nil {
			return err
		}
		if err := b.rank(raw[:k], wire[:m]); err != nil {
			return err
		}
		crc = crc32.Update(crc, crc32.IEEETable, raw[:k])
		if _, err := w.Write(raw[:k]); err != nil {
			return err
		}
		n -= int64(k)
	}
	if err := exact(r, wire[:8]); err != nil {
		return err
	}
	want, ok := parseHex(string(wire[:8]))
	if !ok || want != crc {
		return ErrChecksum
	}
	if err := end(r); err != nil {
		return err
	}
	return w.Flush()
}
