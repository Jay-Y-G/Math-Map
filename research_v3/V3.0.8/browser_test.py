from pathlib import Path
from playwright.sync_api import sync_playwright
import json,time,sys
H=Path(__file__).resolve().parent;file=H/'data/attribute_map.html';D=json.loads((H/'data/fields.json').read_text());out=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);version=b.version
 for w,h in [(1600,960),(1280,800),(720,850)]:
  page=b.new_page(viewport={'width':w,'height':h});err=[];net=[];page.on('pageerror',lambda e:err.append(str(e)));page.on('request',lambda r:net.append(r.url) if r.url.startswith(('http://','https://')) else None);start=time.perf_counter()
  try:page.goto(file.as_uri(),timeout=10000);page.wait_for_function('typeof mapState==="function"',timeout=3000);mode='file_url';file_error=None
  except Exception as e:
   file_error=str(e);mode='exact_html_set_content';page.close();page=b.new_page(viewport={'width':w,'height':h});err=[];net=[];page.on('pageerror',lambda e:err.append(str(e)));page.on('request',lambda r:net.append(r.url) if r.url.startswith(('http://','https://')) else None);page.set_content(file.read_text(),wait_until='load');page.wait_for_function('typeof mapState==="function"',timeout=5000)
  load=time.perf_counter()-start;assert page.evaluate('mapState().anchors')==2584;assert page.evaluate('mapState().key')=='H/nearest/5';start=time.perf_counter()
  for attr in ['H','P','Q','B']:
   page.locator('#attr').select_option(attr)
   for method in ['nearest','kernel']:
    page.locator('#method').select_option(method)
    for radius in ['2','5','10']:
     page.locator('#radius').select_option(radius);assert page.evaluate('mapState().key')==f'{attr}/{method}/{radius}'
  field_switch=(time.perf_counter()-start)/24
  for s in D['samples']:
   page.locator('#sample').select_option(s);page.locator('#layer').select_option('regional');page.locator('#transition').select_option('separate');assert '独立分面' in page.locator('#formula').inner_text();page.locator('#transition').select_option('neutral');assert '中性过渡' in page.locator('#formula').inner_text();page.locator('#sampleNodes button').first.click();assert page.evaluate('mapState().focus')==D['samples'][s]['ids'][0];page.locator('#back').click()
  page.locator('#sample').select_option('smoothness');page.locator('#samples').fill('11');page.locator('#samples').press('Tab');assert len(page.locator('#profile').get_attribute('points').split())==11;old=page.locator('#profile').get_attribute('points');page.locator('#parameter').fill('1.2');page.locator('#parameter').dispatch_event('change');assert page.locator('#profile').get_attribute('points')!=old
  page.locator('#search').fill('K-652A6FA381');page.locator('#results button').first.click();assert page.evaluate('mapState().focus')=='mg:652a6fa3-81e6-5583-a528-4ad555a5af3f';assert '正交分解' in page.locator('#info').inner_text();page.locator('#back').click();page.locator('#reset').click();box=page.locator('#map').bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2;s0=page.evaluate('mapState()');page.mouse.move(x,y);page.mouse.wheel(0,-320);page.wait_for_timeout(120);s1=page.evaluate('mapState()');assert s1['scale']>s0['scale'];page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+35,y+25,steps=4);page.mouse.up();s2=page.evaluate('mapState()');assert s2['dx']!=s1['dx'];page.locator('#reset').click();page.locator('#attr').select_option('H');page.locator('#method').select_option('kernel');page.locator('#layer').select_option('global');page.locator('#radius').select_option('5');page.screenshot(path=str(H/f'viewport_{w}.png'));assert not err and not net,(err,net);mem=page.evaluate('performance.memory ? performance.memory.usedJSHeapSize : null');out.append({'viewport':[w,h],'load':mode,'file_error':file_error,'load_seconds':load,'average_24_switch_seconds':field_switch,'js_heap_bytes':mem,'fields_switched':24,'four_sample_search_back':True,'sampling_and_parameter':True,'pan_zoom':True,'errors':err,'external_requests':net});page.close();print('passed',w,h,mode,file=sys.stderr,flush=True)
 b.close()
print(json.dumps({'browser':version,'results':out},ensure_ascii=False,indent=2))
