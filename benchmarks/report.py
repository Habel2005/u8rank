"""Render the report from measurements. No benchmark numbers are embedded."""
import csv
import json
from pathlib import Path
from statistics import median
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

R = Path('benchmarks/results')


def read(name):
    with (R/name).open() as f:
        return list(csv.DictReader(f))


sizes, pilot, capacity = map(read, ['sizes.csv', 'pilot.csv', 'capacity.csv'])
manifest = json.loads((R/'corpus.json').read_text())
machine = json.loads((R/'machine.json').read_text())
assert len(sizes) == len(manifest)*13 + 6
expected = {row['file']:row['sha256'] for row in manifest}
assert all(x['roundtrip']=='True' and x['decoded_sha256']==expected[x['file']] for x in sizes)
focus = {x['codec']: x for x in sizes if x['file']=='r8311-600000'}
labels = {'C':'UR1 C', 'W':'UR1 W', 'A':'UR1 A', 'base64':'Base64', 'base85':'Base85',
          'base91':'basE91', 'base122':'Base122', 'hex':'Hex', 'base64url':'Base64url',
          'py-C':'UR1 C · Python', 'js-C':'UR1 C · JS', 'raw':'Binary'}
label = lambda name: labels.get(name, name.capitalize())
plt.rcParams.update({'font.size':10, 'axes.spines.top':False, 'axes.spines.right':False,
                    'axes.spines.left':False, 'axes.spines.bottom':False, 'text.color':'#172b3b',
                    'xtick.color':'#37566b', 'ytick.color':'#37566b', 'axes.labelcolor':'#37566b',
                    'axes.titleweight':'bold', 'axes.titlelocation':'left', 'axes.titlepad':13})
fig, axes = plt.subplots(2, 2, figsize=(13, 8.3))
fig.subplots_adjust(left=.085, right=.97, bottom=.11, top=.84, hspace=.52, wspace=.28)
navy, teal, gold, berry = '#233d58', '#008478', '#d17319', '#943f6e'
for ax in axes.flat:
    ax.grid(axis='y', color='#e1e8eb')
    ax.tick_params(length=0, pad=7)
    ax.set_axisbelow(True)
ax = axes[0, 0]
for c, color in [('C',teal),('base64',navy),('base85',gold), ('base91',berry)]:
    pts = sorted((int(x['n']), float(x['overhead_pct'])) for x in sizes
                 if x['file'].startswith('r8311-') and x['codec']==c and int(x['n'])>=41)
    ax.semilogx(*zip(*pts),color=color, marker='.',label=label(c))
ax.set(title='Framed overhead falls with input size', ylabel='Overhead (%)', xlabel='Input bytes, logarithmic scale')
ax.legend(frameon=False, ncol=2, loc='upper right')
ax = axes[0, 1]
cols = ['C', 'W', 'base64', 'base85', 'base91', 'base122']
for j,(key, color, name) in enumerate([('frame',navy,'Text'),('json_utf8',teal,'UTF-8 JSON'),
                                       ('json_ascii',gold,'ASCII JSON')]):
    ax.bar([i+(j-1)*.24 for i in range(len(cols))], [int(focus[c][key])/1000 for c in cols],
           width=.23, color=color, label=name)
ax.set_xticks(range(len(cols)), list(map(label,cols)))
ax.set(title='Escaping changes the comparison', ylabel='Decimal kB for 600,000 bytes', ylim=(0,1830))
ax.legend(frameon=False, ncol=3, loc='upper left')
x = [6, 16, 31, 50, 94, 128, 256, 512, 1024]
ax = axes[1, 0]
for key, color in [('encode_MiBs',teal), ('decode_MiBs',navy)]:
    records = {int(t['M']):float(t[key]) for t in pilot if t['profile']=='C'}
    ax.plot(x,[records[m] for m in x],color=color,marker='o',markersize=4,label=key.split('_')[0].capitalize())
ax.set_xscale('log',base=2)
ax.set_xticks(x, list(map(str,x)))
ax.set(title='Larger integers slow the Python reference', ylabel='Payload throughput (MiB/s)', xlabel='UTF-8 block bytes, logarithmic scale', ylim=(0,7))
ax.legend(frameon=False,ncol=2)
ax = axes[1,1]
for c,color in [('C',teal),('W',navy),('strict',gold)]:
    records = {int(t['M']):float(t['efficiency_pct']) for t in capacity if t['case']==c}
    ax.plot(x, [records[m] for m in x], marker='o',markersize=4,color=color,label=label(c) if c!='strict' else 'Stricter subset')
ax.set_xscale('log',base=2)
ax.set_xticks(x, list(map(str,x)))
ax.set(title='Whole bytes leave some capacity unused', ylabel='Share of ideal rate (%)', xlabel='UTF-8 block bytes, logarithmic scale',ylim=(79,101))
ax.legend(frameon=False,loc='lower right')
fig.text(.055,.94,'U8Rank   /   Density and performance', fontsize=21, weight='bold', color=navy)
fig.text(.056,.894,'Seed 8311 for size measurements     •     16 KiB pilot for Python timing     •     Exact counts for capacity', fontsize=11)
fig.text(.056,.025,'JSON includes both quotes. Throughput excludes framing and setup. The stricter subset removes canonically decomposable scalars.', color='#37566b')
fig.savefig(R/'measurements.png',dpi=150, facecolor='white')
plt.close(fig)

lines = ['# Executed benchmarks', '',
         f"{len(manifest)} synthetic fixtures and {len(sizes)} rows, including raw controls and additional language comparisons. "
         "All recovered byte sequences equalled the inputs. The [raw rows](sizes.csv) include samples, MAD and hashes.", '',
         f"Measured on {machine['cpu']} with {machine['ram']/2**30:g} GiB RAM, {machine['os']}. "
         "See [machine and source revision](machine.json) and [methodology](../../RESEARCH.md).", '',
         '![Measured size and speed, with calculated packing efficiency](measurements.png)', '',
         '## Random fixture of 600,000 bytes', '',
         'Each speed is the input size over the median of five timed trials. Cross-runtime speed differences include API and runtime costs. '
         'JSON sizes include the opening and closing quotes. A dash denotes an inapplicable metric.', '',
         '| Codec | Code points | Text or raw bytes | UTF-8 JSON | ASCII JSON | Encode MiB/s | Decode MiB/s |',
         '|---|---:|---:|---:|---:|---:|---:|']
for c, row in focus.items():
    cells = [f"{int(row[k]):,}" if row[k] else '—' for k in ('codepoints','frame','json_utf8','json_ascii')]
    cells += [f"{float(row[k]):,.2f}" if row[k] else '—' for k in ('enc_MiBs','dec_MiBs')]
    lines.append('| '+' | '.join([label(c)]+cells)+' |')
lines += ['', '## Overhead for all inputs of at least 100,000 bytes', '',
          'Each fixture has equal weight. The figures include all framing. Negative savings mean a larger JSON representation than Base64.', '',
          '| Codec | Inputs | Min % | Median % | Max % | Median JSON savings vs Base64 % |',
          '|---|---:|---:|---:|---:|---:|']
for c in list(focus)[:-2]:
    subset = [r for r in sizes if r['codec']==c and int(r['n'])>=100000]
    pct = [float(r['overhead_pct']) for r in subset]
    saving = [float(r['json_saved_pct']) for r in subset if r['json_saved_pct']]
    cell = f"{median(saving):.3f}" if saving else '—'
    lines.append(f'| {label(c)} | {len(pct)} | {min(pct):.3f} | {median(pct):.3f} | {max(pct):.3f} | {cell} |')
lines += ['', '## Process memory', '',
          'Median peak RSS across three fresh invocations per direction for 2,097,169 bytes. '
          'Includes executable and runtime. See [memory.csv](memory.csv) for individual trials and additional worker measurements.', '',
          '| Path | Encode MiB | Decode MiB |','|---|---:|---:|']
mem = read('memory.csv')
for p in ['u8rank-C','stream-C','u8rank-W','stream-W','u8rank-A','stream-A']:
    peaks = [median(int(x['peak_rss_bytes'])/1048576 for x in mem if x['codec']==p
                    and x['operation']==op and x['n']=='2097169') for op in ('encode','decode')]
    lines.append(f'| {p} | {peaks[0]:.2f} | {peaks[1]:.2f} |')
lines += ['', '## Compressed transport and image storage', '',
          'The [separate transport study](../../RESEARCH.md#compression-and-browser-validation) '
          'tests direct JSON, gzip and Brotli on nine inputs. Base64 beat UR1 C on every compressed fixture. '
          'See [compression trials](compression.csv) and [browser measurements](browser.json).', '',
          '![Relative bytes saved against Base64](compression.png)']
(R/'REPORT.md').write_text('\n'.join(lines)+'\n')
