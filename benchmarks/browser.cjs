/* Optional local verification. Use Playwright Core with an installed Chrome. */
const {chromium}=require('playwright-core')
const {pathToFileURL}=require('node:url')
const fs=require('node:fs')
const assert=require('node:assert/strict')
const url=name=>pathToFileURL('docs/'+name+'.html').href
async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-precise-memory-info']})
  try{
    const page=await browser.newPage({viewport:{width:1200,height:920},offline:true})
    const errors=[]
    page.on('pageerror',e=>errors.push(e.message))
    for(const name of ['demo','index']){
      await page.goto(url(name))
      await page.evaluate(()=>Promise.all([...document.images].map(img=>img.decode())))
      if(process.env.PREVIEW)await page.screenshot({path:'.cache/'+name+'.png'})
      for(const p of 'ACW'){
        await page.selectOption('#profile',p)
        await page.click('#recover')
        assert.match(await page.textContent('#status'),/Exact byte/)
      }
      await page.setViewportSize({width:375,height:800})
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
      await page.setViewportSize({width:1200,height:920})
      await page.evaluate(()=>{
        const dt=new DataTransfer()
        dt.items.add(new File([Uint8Array.of(1,2,255)],'test.bin'))
        document.querySelector('#drop').dispatchEvent(new DragEvent('drop',{dataTransfer:dt}))
      })
      await page.waitForFunction(()=>document.querySelector('#name').textContent==='test.bin')
      for(const id of ['binary','text']){
        const [download]=await Promise.all([page.waitForEvent('download'),page.click('#'+id)])
        const data=fs.readFileSync(await download.path())
        if(id==='binary')assert.deepEqual(data,Buffer.from([1,2,255]))
        else assert.equal(data.toString(),await page.inputValue('#frame'))
      }
      await page.fill('#frame','UR1C00000000:ffffffff')
      await page.click('#recover')
      assert(await page.isHidden('#binary'))
    }
    await page.goto(url('images'))
    await page.click('#lazy')
    await page.waitForFunction(()=>urls.size>0&&urls.size<100)
    await page.evaluate(()=>window.scrollTo(0,document.body.scrollHeight))
    await page.waitForFunction(()=>!document.querySelector('#grid img').hasAttribute('src')&&urls.size>0)
    await page.click('#clear')
    assert.equal(await page.evaluate(()=>urls.size),0)
    const rows=await page.evaluate(()=>experiment())
    assert.equal(rows.length,18)
    assert(rows.every(r=>r.live===(r.format==='data'?0:r.n)))
    assert.equal(await page.evaluate(()=>urls.size),0)
    assert.deepEqual(errors,[])
    fs.writeFileSync('benchmarks/results/browser.json',JSON.stringify({chrome:browser.version(),rows},null,2)+'\n')
    console.log(await page.textContent('#log'))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
