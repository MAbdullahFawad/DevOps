from playwright.sync_api import sync_playwright
import requests, time, json
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome',headless=True)
 for host in ['localhost:4200','13.211.35.29']:
  page=b.new_page(viewport={'width':1440,'height':960})
  u='http://'+host
  page.goto(u,wait_until='networkidle')
  page.get_by_role('button',name='Load sample').click()
  page.get_by_text('Benchmark sample loaded',exact=False).wait_for()
  page.get_by_role('button',name='Analyze flow').click()
  page.locator('h3',has_text='password').wait_for()
  print(host,page.locator('h3').all_text_contents())
  page.evaluate("document.querySelectorAll('.reveal').forEach(el=>el.classList.add('in'))")
  page.wait_for_timeout(950)
  page.screenshot(path='paper/console.png' if host.startswith('13.') else 'paper/local-preview.png',full_page=True)
  page.set_viewport_size({'width':390,'height':844})
  print('mobile width',page.evaluate('document.documentElement.scrollWidth'))
  page.close()
 b.close()
out={}
for host in ['localhost:4200','13.211.35.29']:
 u='http://'+host+'/api/'
 s=requests.Session()
 sample=s.get(u+'sample').json()
 times=[]
 for i in range(31):
  start=time.perf_counter()
  r=s.post(u+'predict',json=sample,timeout=15)
  elapsed=1000*(time.perf_counter()-start)
  assert r.status_code==200 and r.json()['predicted_attack_type']=='password'
  if i: times.append(round(elapsed,2))
 out[host]=times
 print(host,sorted(times)[14:16],max(times))
open('paper/latency.json','w').write(json.dumps(out,indent=2))
