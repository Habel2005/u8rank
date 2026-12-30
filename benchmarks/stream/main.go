// A small streaming driver for the isolated memory experiment.
package main

import (
	ur "github.com/Habel2005/u8rank"
	"io"
	"os"
)

func main() {
	file, err := os.Open(os.Args[2])
	if err != nil {
		panic(err)
	}
	defer file.Close()
	st, err := file.Stat()
	if err != nil {
		panic(err)
	}
	if os.Args[1] == "encode" {
		err = ur.EncodeStream(io.Writer(os.Stdout), file, st.Size(), os.Args[3])
	} else {
		err = ur.DecodeStream(os.Stdout, file, st.Size(), ur.DefaultLimit)
	}
	if err != nil {
		panic(err)
	}
}
