from pathlib import Path
from playwright.sync_api import sync_playwright
import os
root=Path(__file__).resolve().parent
checks=[]
def check(name,condition):
    assert condition,name
    checks.append(name)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1366,'height':960},accept_downloads=True)
    page.set_default_timeout(5000)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    if os.environ.get('TRIPSPLIT_FILE')=='1': page.goto((root/'index.html').as_uri())
    else: page.set_content((root/'index.html').read_text())
    def text(i): return page.locator('#'+i).inner_text()
    def click(i): page.click('#'+i)
    def fill(i,v): page.fill('#'+i,v)
    def sel(i,v): page.select_option('#'+i,v)
    def state(): return page.evaluate('TripSplitter.getState()')
    def nets(): return page.evaluate('TripSplitter.balances(TripSplitter.getState()).map(x=>x.net.toFixed(2))')
    check('Startup succeeded',not page.locator('#startupNotice').is_visible())
    click('personSubmit');check('Empty name rejected', 'Enter a participant' in text('personError'))
    click('expenseSubmit');check('Expense before participants rejected','Add a participant' in text('expenseError'))
    click('demoBtn');check('Sample total INR 6000',text('totalStat')=='₹6,000.00')
    check('Sample original balances',nets()==['2600.00','-600.00','-600.00','-1400.00'])
    for shortcut in ['headerAddExpense','listAddExpense']:
        click(shortcut);check(shortcut+' works',page.locator('#expenseId').evaluate('(e)=>e===document.activeElement') or page.locator('#expenseEntry').evaluate('(e)=>{const r=e.getBoundingClientRect();return r.top<innerHeight&&r.bottom>0}'))
    check('Add expense button visible',page.locator('#expenseSubmit').is_visible())
    click('selectAll');check('Select all',text('benefCount')=='4 selected');click('selectNone');check('Select none',text('benefCount')=='0 selected')
    # manual dated rate and FX validation
    fill('expenseTitle','Foreign dinner');fill('expenseAmount','10.01');sel('expenseCurrency','EUR');fill('expenseDate','2025-01-01');sel('expensePayer','P1');page.locator('#beneficiaries input[value=P2]').check();page.locator('#beneficiaries input[value=P3]').check();sel('splitMode','weights');fill('share-P2','2');fill('share-P3','1');click('expenseSubmit');check('Missing historical rate blocked','No rate' in text('expenseError'))
    fill('rateDate','2025-01-01');sel('rateCurrency','EUR');fill('rateValue','90.125');click('rateSubmit');check('Dated rate saved',len(state()['rates'])==3)
    check('Rate and conversion preview','₹902.15' in text('fxPreview'))
    click('expenseSubmit');check('FX expense saved',state()['expenses'][-1]['amount']=='902.15')
    check('Weighted exact shares',page.evaluate('TripSplitter.split("902.15",["P2","P3"],"weights",{P2:"2",P3:"1"}).map(x=>x.share)')==['601.43','300.72'])
    check('Zero net after FX','Net sum ₹0.00' in text('audit'))
    fill('rateValue','91');click('rateSubmit');check('Rate snapshot stable',state()['expenses'][-1]['rate']=='90.125')
    page.locator('[data-exp-edit=EXP004]').click();check('Editing restores FX and weights',page.input_value('#expenseCurrency')=='EUR' and page.input_value('#share-P2')=='2.00');click('cancelExpense')
    # percentages and rounding
    fill('expenseTitle','Tiny');fill('expenseAmount','0.01');sel('expensePayer','P1');click('selectAll');sel('splitMode','percent');
    for i in range(1,5): fill('share-P'+str(i),'25')
    fill('share-P4','24');click('expenseSubmit');check('Invalid percentage rejected','100.00%' in text('expenseError'));fill('share-P4','25');click('expenseSubmit');check('One paisa split accepted',state()['expenses'][-1]['amount']=='0.01')
    fill('expenseId','exp001');fill('expenseTitle','Duplicate');fill('expenseAmount','0');sel('expensePayer','P1');click('selectAll');click('expenseSubmit');check('Duplicate ID rejected','Duplicate' in text('expenseError'))
    fill('expenseId','ZERO');click('expenseSubmit');check('Zero amount accepted',state()['expenses'][-1]['amount']=='0.00')
    fill('expenseTitle','Invalid');fill('expenseAmount','-1');sel('expensePayer','P1');click('selectAll');click('expenseSubmit');check('Negative rejected','non-negative' in text('expenseError'));fill('expenseAmount','1');click('selectNone');click('expenseSubmit');check('Empty beneficiaries rejected','at least one' in text('expenseError'));page.locator('[data-exp-edit=EXP001]').click();click('cancelExpense')
    # partial settlement
    page.locator('[data-transfer]').first.click();from_id=page.input_value('#paymentFrom');to_id=page.input_value('#paymentTo');check('Settlement button pre-fills payment',bool(from_id and to_id));old=page.evaluate('TripSplitter.balances(TripSplitter.getState()).find(x=>x.id==="'+from_id+'").net.toFixed(2)');fill('paymentAmount','0.01');click('paymentSubmit');check('Partial payment saved',state()['payments'][-1]['amount']=='0.01');check('Partial payment adjusts residual',page.evaluate('TripSplitter.balances(TripSplitter.getState()).find(x=>x.id==="'+from_id+'").net.sub("'+old+'").toFixed(2)')=='0.01');check('Zero net after partial payment','Net sum ₹0.00' in text('audit'))
    fill('paymentAmount','999999');click('paymentSubmit');check('Overpayment rejected','exceeds' in text('paymentError'))
    page.locator('[data-exp-edit=EXP002]').click();fill('expenseAmount','1201');click('expenseSubmit');check('Expense edit preserves payment ledger',len(state()['payments'])==1)
    page.locator('[data-payment-delete="0"]').click();click('confirmCancel');check('Cancel payment delete',len(state()['payments'])==1);page.locator('[data-payment-delete="0"]').click();click('confirmOK');check('Remove payment record',len(state()['payments'])==0)
    page.locator('[data-exp-delete=ZERO]').click();click('confirmOK');check('Delete expense',not any(e['id']=='ZERO' for e in state()['expenses']))
    page.locator('[data-person-delete=P1]').click();check('Referenced participant protected','Cannot remove' in text('personError'))
    fill('personName','Extra');click('personSubmit');check('Add participant',state()['people'][-1]['name']=='Extra');page.locator('[data-person-edit=P5]').click();fill('personName','Extra edited');click('personSubmit');check('Edit participant',state()['people'][-1]['name']=='Extra edited');page.locator('[data-person-delete=P5]').click();click('confirmOK');check('Delete unused participant',len(state()['people'])==4)
    fill('expenseSearch','Foreign');check('Search',text('visibleCount')=='1 record');fill('expenseSearch','');sel('categoryFilter','Food');check('Category filter','Lunch' in text('expenseList'));sel('categoryFilter','')
    click('csvBtn');check('CSV fallback available',page.locator('#reportFallback').is_visible());csv=page.input_value('#reportText');check('CSV includes currency and payment fields',all(s in csv for s in ['EUR','90.125','Payment date','Exact minimum','Net sum']));click('selectReport');click('closeReport');click('pdfBtn');check('PDF preview displays expense and optimizer',all(s in text('pdfPreviewBody') for s in ['Foreign dinner','Exact plan','Dated exchange rates']));page.evaluate('window.print=()=>window.printCalled=true');click('printNow');check('Print action called',page.evaluate('window.printCalled===true'));click('closePdf')
    click('gapBtn');click('confirmOK');check('Greedy vs exact gap demonstrated','Greedy: 4 transfers · Exact minimum: 3 · Gap: 1' in text('comparison'));check('Exact plan shown',page.locator('[data-transfer]').count()==3);sel('planMode','greedy');check('Greedy plan switch',page.locator('[data-transfer]').count()==4);sel('planMode','exact')
    page.locator('[data-transfer]').first.click();click('paymentSubmit');check('Full payment reduces transfer count',page.locator('[data-transfer]').count()==2)
    if os.environ.get('TRIPSPLIT_FILE')=='1':
        page.reload();check('File storage persists after reload',len(state()['payments'])==1)
    page.set_viewport_size({'width':320,'height':800});check('Mobile layout fits viewport',page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
    click('resetBtn');click('confirmOK');check('Reset clears records',not state()['people'] and not state()['payments'] and not state()['rates']);check('No uncaught JS errors',not errors)
    browser.close()
print(f'{len(checks)} browser checks passed')
for i,c in enumerate(checks,1): print(f'{i:02d} PASS {c}')
