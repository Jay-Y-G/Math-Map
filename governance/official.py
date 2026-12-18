"""Developer checks for the frozen official page, independent of experimental schemas."""
import json
import sys
from pathlib import Path
from frozen import rp

HTML = 'd94c6800131f391c3332c054a7590009e772ca0082fa0dea79cc08e7fc5a2c63'
PARENT = 'b21269508dcf247b30fac90d1b1d1a99f56863d3d117d6ce84d6014d0df161be'
CHILD = '961a33e56842968e1e7afe26222f1b9924f300f3ee4b22ccddfc843499819506'


def delta(root):
    manifests = []
    for tag,anchor in [('275',PARENT),('276',CHILD)]:
        path = root/f'CHECKPOINT_V{tag}_MANIFEST.json'
        rp.require(rp.sha(path)==anchor,'checkpoint digest')
        obj = json.loads(path.read_bytes())
        rp.require(obj['authority_sha256']==rp.AUTH,'authority drift')
        for k,v in obj['added_files'].items():
            rp.verify_file(root/k,dict(v,path=k))
        manifests.append(obj)
    p,c = manifests
    rp.require(c['parent']==p['version'] and c['parent_manifest_sha256']==PARENT,'parent')
    rp.require(not p['added_files'].keys() & c['added_files'].keys(),'overlap')
    state = 'PROJECT_STATE.md'
    rp.require(set(c['changed_files'])=={state},'change scope')
    change = c['changed_files'][state]
    rp.require(change['before']==p['changed_files'][state]['after'],'state chain')
    rp.verify_file(root/'handoff/external/V2.7.5_PROJECT_STATE.md',dict(change['before'],path=state))
    rp.verify_file(root/state,dict(change['after'],path=state))
    rp.require(rp.sha(root/rp.P/'data/math_knowledge_graph.json')==rp.AUTH,'graph')
    return dict(parent_added=len(p['added_files']),child_added=len(c['added_files']),changed=[state])


def browse(root, executable, mode='file'):
    from playwright.sync_api import sync_playwright
    page = root/rp.P/'audit_v276_FC/math_graph_latest.html'
    rp.require(rp.sha(page)==HTML,'official page')
    results = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=executable,headless=True)
        for width,height in [(1600,960),(1280,800),(720,850)]:
            errors = []
            tab = browser.new_page(offline=True,viewport=dict(width=width,height=height))
            tab.set_default_timeout(10000)
            tab.on('pageerror',lambda e:errors.append(str(e)))
            tab.on('request',lambda r:errors.append('network') if r.url.startswith(('http:','https:')) else None)
            if mode=='content':
                tab.set_content(page.read_text(encoding='utf8'))
            else:
                tab.goto(page.resolve().as_uri())
            counts = tab.evaluate("""() => {
              const d=JSON.parse(document.getElementById('graph-data').textContent);
              const ids=new Set(d.nodes.map(x=>x.id));
              return [ids.size,new Set(d.relations.map(e=>e.id)).size,
                d.relations.every(e=>ids.has(e.source)&&ids.has(e.target))];
            }""")
            rp.require(counts==[2584,6176,True],'graph coverage')
            search = tab.locator('#search')
            search.fill('K-652A6FA381')
            tab.locator('#results').get_by_text('正交分解',exact=False).first.wait_for()
            search.press('Enter')
            tab.locator('#fit').click()
            tab.locator('#graph').wait_for()
            tab.wait_for_function("""() => {
              const c=document.getElementById('graph');
              return c.width*c.height>0 && c.getContext('2d').getImageData(0,0,c.width,c.height).data.some(x=>x);
            }""")
            tab.locator('#defaultView').click()
            rp.require(not search.input_value() and not errors,'reset or browser errors')
            results.append(dict(mode=mode,width=width,height=height,counts=counts,browser=browser.version))
            tab.close()
        browser.close()
    return results


if __name__=='__main__':
    print(json.dumps(delta(Path(sys.argv[1])) if len(sys.argv)==2 else browse(Path(sys.argv[1]),*sys.argv[2:])))
