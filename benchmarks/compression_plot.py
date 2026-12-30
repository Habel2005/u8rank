import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root = Path('benchmarks/results')
with (root/'compression.csv').open() as f:
    data = list(csv.DictReader(f))
assert len(data) == 36
fig, panels = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
fig.subplots_adjust(left=.1, right=.98, top=.67, bottom=.19)
fig.text(.03, .9, 'What changes when JSON is compressed?', fontsize=17, weight='bold')
fig.text(.03, .81, 'Each bar shows bytes saved against Base64 on the same input. Negative values mean more bytes on the wire.', fontsize=10)
for panel, (field, title) in zip(panels, [('json','Direct JSON'), ('gzip','gzip · level 6'), ('brotli','Brotli · quality 5')]):
    for j, (codec, color) in enumerate(zip(['Base85','basE91','UR1 C'],['#648577','#223f3a','#d74620'])):
        for i, name in enumerate(['r8311-600000','image1.jpeg','image1.png','image1.webp']):
            values = {r['codec']:int(r[field]) for r in data if r['file']==name}
            pct = 100*(1-values[codec]/values['Base64'])
            panel.barh(3-i+(1-j)*.24, pct, height=.21, color=color, label=codec if i==0 else None)
    panel.set_yticks(range(4),['WebP','PNG','JPEG','Random'])
    panel.set_xticks([-10,-5,0,5,10],['−10%','−5%','0','5%','10%'])
    panel.set_xlim(-12,12)
    panel.axvline(0,color='black',lw=.7)
    panel.set_title(title,loc='left',weight='bold')
    panel.spines[:].set_visible(False)
    panel.tick_params(length=0)
fig.legend(*panels[0].get_legend_handles_labels(),ncol=3,loc='lower center',frameon=False)
fig.savefig(root/'compression.png',dpi=150)
