# Sources and licenses

The Go, Python and JavaScript codecs are independent implementations. Their runtimes provide all production dependencies. The following third-party software and data support the study.

| Component | Version or identity | Use and license |
|---|---|---|
| [Kevin Albertson, Base122](https://github.com/kevinAlbs/Base122) | Git blob `ad931641f6d4985eae83b10101f61bbe912786b0` for base122.js and `7eb419b3575942bf6da14797356eba9f4c7556cc` for LICENSE.txt | Unmodified [benchmark source](benchmarks/vendor/base122/base122.js) and [MIT notice](benchmarks/vendor/base122/LICENSE.txt). Only in-memory encode and decode are used. |
| [node-base91](https://github.com/Equim-chan/base91) | 0.3.4 | BSD-3-Clause, benchmark dependency |
| [base2048](https://github.com/qntm/base2048), [base32768](https://github.com/qntm/base32768), [base65536](https://github.com/qntm/base65536) | 3.0.0, 5.0.1, 5.0.0 respectively | MIT, benchmark dependencies |
| [Unicode Character Database](https://www.unicode.org/Public/15.0.0/ucd/) | 15.0.0 tables compared to Python 15.1.0 | Derived code point lists, [Unicode License](alphabets/UNICODE-LICENSE.txt) |

The [lockfile](benchmarks/package-lock.json) pins npm tarballs by integrity digest. Their licenses ship with the individual installations. Installed dependency trees are excluded from the source archive. Python 3.13.2 standard library supplied the b85, URL-safe Base64 and hex comparisons. Go 1.26.3 supplied padded Base64. [Pillow](https://github.com/python-pillow/Pillow) 11.1.0 generates raster fixtures. [Matplotlib](https://github.com/matplotlib/matplotlib) 3.10.1 renders measurement plots. Neither is required by the codecs. The accompanying synthetic inputs originate from [this generator](benchmarks/fixtures.py). See the [survey](RESEARCH.md) for algorithm attribution.
