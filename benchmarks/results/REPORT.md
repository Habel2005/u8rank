# Executed benchmarks

59 synthetic fixtures and 773 rows, including raw controls and additional language comparisons. All recovered byte sequences equalled the inputs. The [raw rows](sizes.csv) include samples, MAD and hashes.

Measured on Apple M2 with 8 GiB RAM, macOS-26.0.1-arm64-arm-64bit-Mach-O. See [machine and source revision](machine.json) and [methodology](../../RESEARCH.md).

![Measured size and speed, with calculated packing efficiency](measurements.png)

## Random fixture of 600,000 bytes

Each speed is the input size over the median of five timed trials. Cross-runtime speed differences include API and runtime costs. JSON sizes include the opening and closing quotes. A dash denotes an inapplicable metric.

| Codec | Code points | Text or raw bytes | UTF-8 JSON | ASCII JSON | Encode MiB/s | Decode MiB/s |
|---|---:|---:|---:|---:|---:|---:|
| Binary | — | 600,000 | — | — | — | — |
| UR1 A | 736,385 | 736,385 | 736,387 | 736,387 | 60.23 | 110.93 |
| UR1 C | 634,013 | 714,307 | 714,309 | 1,035,485 | 55.82 | 107.92 |
| UR1 W | 619,436 | 711,133 | 711,135 | 1,077,923 | 60.14 | 96.69 |
| Base64 | 800,000 | 800,000 | 800,002 | 800,002 | 1,485.92 | 2,218.20 |
| basE91 | 737,845 | 737,845 | 743,788 | 743,788 | 96.26 | 30.18 |
| Base122 | 654,814 | 685,715 | 1,365,109 | 1,514,148 | 14.41 | 81.04 |
| Base2048 | 436,364 | 1,074,713 | 1,074,715 | 2,560,071 | 76.71 | 15.34 |
| Base32768 | 320,000 | 957,784 | 957,786 | 1,920,002 | 74.27 | 17.13 |
| Base65536 | 300,000 | 1,070,791 | 1,070,793 | 2,824,748 | 75.47 | 15.59 |
| Hex | 1,200,000 | 1,200,000 | 1,200,002 | 1,200,002 | 1,628.08 | 1,580.85 |
| Base64url | 800,000 | 800,000 | 800,002 | 800,002 | 471.74 | 286.60 |
| Base85 | 750,000 | 750,000 | 750,002 | 750,002 | 22.73 | 13.87 |
| UR1 C · Python | 634,013 | 714,307 | 714,309 | 1,035,485 | 3.35 | 4.70 |
| UR1 C · JS | 634,013 | 714,307 | 714,309 | 1,035,485 | 3.54 | 15.18 |

## Overhead for all inputs of at least 100,000 bytes

Each fixture has equal weight. The figures include all framing. Negative savings mean a larger JSON representation than Base64.

| Codec | Inputs | Min % | Median % | Max % | Median JSON savings vs Base64 % |
|---|---:|---:|---:|---:|---:|
| Binary | 18 | 0.000 | 0.000 | 0.000 | — |
| UR1 A | 18 | 22.728 | 22.731 | 22.748 | 7.952 |
| UR1 C | 18 | 19.049 | 19.051 | 19.068 | 10.712 |
| UR1 W | 18 | 18.520 | 18.522 | 18.539 | 11.108 |
| Base64 | 18 | 33.333 | 33.333 | 33.336 | 0.000 |
| basE91 | 18 | 14.286 | 22.974 | 23.077 | 6.993 |
| Base122 | 18 | 14.286 | 14.286 | 14.287 | -70.541 |
| Base2048 | 18 | -27.273 | 79.223 | 118.183 | -34.418 |
| Base32768 | 18 | 6.667 | 59.631 | 60.001 | -19.723 |
| Base65536 | 18 | 50.000 | 78.513 | 100.000 | -33.884 |
| Hex | 18 | 100.000 | 100.000 | 100.000 | -50.000 |
| Base64url | 18 | 33.333 | 33.333 | 33.336 | 0.000 |
| Base85 | 18 | 25.000 | 25.000 | 25.000 | 6.250 |

## Process memory

Median peak RSS across three fresh invocations per direction for 2,097,169 bytes. Includes executable and runtime. See [memory.csv](memory.csv) for individual trials and additional worker measurements.

| Path | Encode MiB | Decode MiB |
|---|---:|---:|
| u8rank-C | 14.67 | 12.58 |
| stream-C | 4.28 | 4.30 |
| u8rank-W | 14.66 | 12.58 |
| stream-W | 4.17 | 4.20 |
| u8rank-A | 14.62 | 14.17 |
| stream-A | 4.31 | 4.38 |

## Compressed transport and image storage

The [separate transport study](../../RESEARCH.md#compression-and-browser-validation) tests direct JSON, gzip and Brotli on nine inputs. Base64 beat UR1 C on every compressed fixture. See [compression trials](compression.csv) and [browser measurements](browser.json).

![Relative bytes saved against Base64](compression.png)
