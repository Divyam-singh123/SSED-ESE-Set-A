import base64, html, json, os, subprocess, time, urllib.parse, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader

out = Path('evidence')
k = ['kubectl','-n','bookstore']
processes, shots, issues = [], [], []
def get(url):
    with urllib.request.urlopen(url,timeout=6) as r:
        return r.read().decode()
def save(name, value):
    (out/name).write_text(value if isinstance(value,str) else json.dumps(value,indent=2))
def snap(name, title):
    page.screenshot(path=str(out/(name+'.png')))
    shots.append((name,title))
def record(name,title,body):
    page.set_content('<body style="padding:32px;background:#112234;color:#eef6ff;font:22px monospace"><h2 style="color:#6be5ce">'+html.escape(title)+'</h2><pre style="white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.45">'+html.escape(body)+'</pre></body>')
    snap(name,title)
def visit(url,name,title):
    page.goto(url,wait_until='domcontentloaded',timeout=25000)
    page.wait_for_timeout(5500)
    snap(name,title)
def require(ok,detail):
    if not ok:
        print('::warning::'+detail)
        issues.append(detail)
def report():
    c=Canvas(str(out/'Live-results.pdf'),pagesize=(842,595))
    for name,title in shots:
        c.setFont('Helvetica-Bold',18)
        c.drawString(25,557,title)
        c.setFont('Helvetica',10)
        c.drawString(25,535,'Divyam Singh   |   202401100300104   |   AI316B   |   Set A   |   Kind on GitHub Actions')
        c.drawImage(ImageReader(str(out/(name+'.png'))),24,46,794,477,preserveAspectRatio=True)
        c.drawString(24,21,(out/'run.txt').read_text().splitlines()[0])
        c.showPage()
    if shots: c.save()
def query(expr):
    url=prom+'/api/v1/query?'+urllib.parse.urlencode({'query':expr})
    return json.loads(get(url))['data']['result']
web='http://127.0.0.1:8080'
api='http://127.0.0.1:3001'
prom='http://127.0.0.1:9090'
graf='http://127.0.0.1:3000'
try:
    for svc,port in [('frontend','8080:80'),('backend','3001:3000'),('prometheus','9090:9090')]:
        processes.append(subprocess.Popen(k+['port-forward','svc/'+svc,port,'--address','127.0.0.1'],stdout=subprocess.DEVNULL))
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True)
        page=browser.new_page(viewport={'width':1540,'height':925})
        record('01-resources','kubectl -n bookstore get pods,svc,pvc',(out/'resources.txt').read_text())
        if (out/'registry.txt').exists():
            record('02-registry','GitHub Container Registry | Published images','\n'.join(x for x in (out/'registry.txt').read_text().splitlines() if 'ghcr.io/' in x or 'digest:' in x or 'Both pushes' in x))
        for url in [api+'/health',web+'/api/books',prom+'/-/ready']:
            for i in range(45):
                try:
                    get(url)
                    break
                except Exception:
                    if i==44: raise RuntimeError("Unavailable endpoint "+url)
                    time.sleep(2)
        save('books.json',json.loads(get(web+'/api/books')))
        page.goto(web)
        btn=page.get_by_role('button',name='Place demo order').first
        btn.wait_for(timeout=15000)
        page.wait_for_timeout(500)
        snap('03-catalogue','React catalogue loaded from PostgreSQL')
        messages=[]
        def dialog(d):
            messages.append(d.message)
            d.accept()
        page.on('dialog',dialog)
        with page.expect_response(lambda r:r.url.endswith('/api/orders')) as event:
            btn.click()
        res=event.value
        data=res.json()
        require(res.status==201 and 'orderId' in data,'Check demo order response')
        order={'url':res.url,'status':res.status,'response':data,'dialog':messages}
        save('order.json',order)
        record('04-order','Demo order | Browser response',json.dumps(order,indent=2))
        for i in range(15): get(web+'/api/books')
        metrics=get(api+'/metrics')
        save('metrics.txt',metrics)
        record('05-metrics','GET /metrics | Selected live samples','\n'.join(x for x in metrics.splitlines() if x.startswith(('http_requests_total{','process_cpu_seconds_total ','process_resident_memory_bytes ')))[:1100])
        for i in range(24):
            targets=json.loads(get(prom+'/api/v1/targets'))['data']['activeTargets']
            if {'backend','cadvisor'} <= {x['labels']['job'] for x in targets if x['health']=='up'}:break
            time.sleep(3)
        summary=[{key:x[key] for key in ['scrapeUrl','health','lastError','lastScrape']} for x in targets]
        save('targets.json',summary)
        require({'backend','cadvisor'} <= {x['labels']['job'] for x in targets if x['health']=='up'},'Check Prometheus targets')
        record('06-targets','Prometheus | Active targets',json.dumps(summary,indent=2))
        visit(prom+'/targets','07-prometheus','Prometheus targets page')
        expressions=(Path('monitoring/queries.txt').read_text().strip().split('\n\n'))
        for idx,expr in enumerate(expressions[:3]):
            for i in range(12):
                result=query(expr)
                if result:break
                time.sleep(3)
            require(bool(result),'No data for '+expr)
            save('query'+str(idx+1)+'.json',result)
            record('08-query'+str(idx+1),['HTTP requests per second','Request counts by status','Bookstore container CPU in cores'][idx],expr+'\n\nPrometheus instant query result\n'+json.dumps(result,indent=2)[:1050])
        subprocess.run(k+['rollout','status','deployment/grafana','--timeout=90s'],check=True)
        processes.append(subprocess.Popen(k+['port-forward','svc/grafana','3000:3000','--address','127.0.0.1'],stdout=subprocess.DEVNULL))
        for i in range(30):
            try:
                get(graf+'/api/health')
                break
            except Exception:
                if i==29: raise
                time.sleep(1)
        password=base64.b64decode(subprocess.check_output(k+['get','secret','book-auth','-o','jsonpath={.data.GRAFANA_PASSWORD}'])).decode()
        login=page.request.post(graf+'/login',data={'user':'admin','password':password})
        if not login.ok: raise RuntimeError('Grafana local login failed')
        def create(path,body):
            reply=page.request.post(graf+path,data=body,headers={'X-Disable-Provenance':'true'})
            if not reply.ok:
                save('grafana-api-error.txt',path+' '+str(reply.status)+' '+reply.text()[:1000])
                raise RuntimeError('Grafana provisioning failed at '+path+' '+str(reply.status))
            return reply.json()
        create('/api/datasources',{'name':'Prometheus','type':'prometheus','uid':'prom','isDefault':True,'access':'proxy','url':'http://prometheus:9090','jsonData':{'timeInterval':'10s'}})
        create('/api/dashboards/db',{'dashboard':json.loads(Path('monitoring/dashboard.json').read_text()),'overwrite':True})
        dash=page.request.get(graf+'/api/dashboards/uid/bookstore').json()['dashboard']
        save('dashboard-export.json',dash)
        dashurl=graf+'/d/bookstore/online-bookstore-monitoring?from=now-10m&to=now&kiosk'
        visit(dashurl,'09-dashboard','Grafana | Online Bookstore Monitoring')
        require('HTTP requests per second' in page.locator('body').inner_text(),'Check Grafana dashboard')
        create('/api/folders',{'uid':'bookstore-alerts','title':'Bookstore'})
        rule=json.loads(Path('verification/rule.json').read_text())
        create('/api/v1/provisioning/alert-rules',rule)
        path='/api/v1/provisioning/folder/bookstore-alerts/rule-groups/Bookstore%20checks'
        group=page.request.get(graf+path)
        if group.ok:
            payload=group.json()
            payload['interval']=30
            updated=page.request.put(graf+path,data=payload,headers={'X-Disable-Provenance':'true'})
            if not updated.ok: print('Using Grafana default evaluation interval')
            save('active-group.json',page.request.get(graf+path).json())
        test="const t=setInterval(()=>fetch('http://127.0.0.1:3000/demo-503').then(r=>r.text()).catch(()=>{}),500);setTimeout(()=>clearInterval(t),280000)"
        processes.append(subprocess.Popen(k+['exec','deployment/backend','--','node','-e',test]))
        seen=set()
        for i in range(30):
            time.sleep(9)
            reply=page.request.get(graf+'/api/prometheus/grafana/api/v1/rules')
            if not reply.ok: continue
            if i%4==0:save('evaluation.json',reply.json())
            rules=[r for g in reply.json()['data']['groups'] for r in g['rules'] if 'Bookstore HTTP' in r.get('name','')]
            if not rules: continue
            state=rules[0].get('state','unknown').lower()
            print('Grafana alert state',state,flush=True)
            if state in ('pending','firing','alerting') and state not in seen:
                seen.add(state)
                save('rule-'+state+'.json',rules)
                record('10-rule-'+state,'Grafana alert | Live evaluation',json.dumps({x:rules[0].get(x) for x in ['name','state','health','duration','lastEvaluation','lastError']},indent=2)+'\n\n5xx share (%)\n'+json.dumps(query(expressions[3]),indent=2))
                visit(graf+'/alerting/list','11-alert-'+state,'Grafana alert rules | '+state)
                if state in ('firing','alerting'):break
        require(bool(seen & {'firing','alerting'}),'Firing state was not observed')
        visit(dashurl,'12-dashboard','Grafana during the controlled HTTP 503 test')
        browser.close()
finally:
    status=subprocess.run(k+['get','pods,svc,pvc'],capture_output=True,text=True)
    if status.returncode==0:save('final-status.txt',status.stdout)
    logs=subprocess.run(k+['logs','deployment/grafana','--tail=120'],capture_output=True,text=True)
    save('grafana-diagnostics.txt','\n'.join(line[:550] for line in logs.stdout.splitlines() if ('level=error' in line or 'level=warn' in line) and not any(x in line.lower() for x in ['password','token','secret','cookie','authorization'])))
    for p in processes:
        if p.poll() is None: p.terminate()
    report()
if issues: raise RuntimeError(' | '.join(issues))
