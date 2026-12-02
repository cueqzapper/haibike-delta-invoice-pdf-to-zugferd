import random,sys,os,time,json,glob,collections
from decimal import Decimal as D
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/..'); os.makedirs(H+'/out',exist_ok=True)
for o in glob.glob(H+'/out/*.pdf'): os.remove(o)
from einv import *
from reportlab.pdfgen import canvas
random.seed(2706); N=200
def de(v,n=2): return f'{v:,.{n}f}'.replace(',','_').replace('.',',').replace('_','.')
def vid():
    b=''.join(str(random.randint(0,9)) for _ in range(7)); b=str(random.randint(1,9))+b; p=10
    for c in b: s=(int(c)+p)%10 or 10; p=2*s%11
    return 'DE'+b+str((11-p)%10)
ITEMS=['Montage Regal','Wartung Pumpe, jährlich','Kabel 3x1,5 mm²','Beratung & Planung','Fracht','Dichtung Ø 40','Schraube M8 x 20']
A=dict(no=r'^Rechnungsnummer: (\S+)',date=r'^Rechnungsdatum: (\d\d\.\d\d\.\d{4})',delivery=r'^Leistungsdatum: (\S+)',terms=r'^Zahlung: (.+)$',vat=r'USt-IdNr\.: (\S+)',seller=r'^Absender: (.+)$',saddr=r'^Anschrift: (.+)$',buyer=r'^An: (.+)$',baddr=r'^Adresse: (.+)$',
 currency=r'^Alle Beträge in (\S+)$',start='Pos',end='Nettosumme',line=r'^\s*\d+\s+(?P<name>\S.*?)\s{2,}(?P<qty>-?[\d.,]+)\s+(?P<price>-?[\d.,]+)\s+(?P<rate>\d+) ?%\s+(?P<net>-?[\d.,]+)\s*$',net=r'Nettosumme\s+([\d.,]+)',vatline=r'zzgl\. (\d+) ?% USt\s+([\d.,]+)',gross=r'Gesamtbetrag\s+([\d.,]+)')
B=dict(A,no=r'^Beleg-Nr\. (\S+)',date=r'^Datum (\d\d\.\d\d\.\d{4})',start='Menge',end='Summe netto',line=r'^\s*(?P<qty>-?[\d.,]+)\s{2,}(?P<name>\S.*?)\s{2,}(?P<rate>\d+) ?%\s+(?P<price>-?[\d.,]+)\s+(?P<net>-?[\d.,]+)\s*$',net=r'Summe netto\s+([\d.,]+)',vatline=r'MwSt (\d+) ?%\s+([\d.,]+)',gross=r'Zahlbetrag\s+([\d.,]+)')
ERR=['none']*12+['wrong_total','wrong_line','per_line_vat','bad_vat_id','smudged_qty','wrapped_name','no_date','swapped_rate']
MORE=['no_delivery','discount','reverse_charge','credit_note','no_terms',
 # found by a reviewer of v2 or added because of that review: consistent sums, but outside the scope
 'usd','chf_total','no_currency','two_currencies','negative_price','negative_pair','foreign_buyer','foreign_vat','three_decimals']
EXTRA=10*len(MORE)
def make(i):
    lay='AB'[i%2]; e=ERR[i%20] if i<N else MORE[(i-N)%len(MORE)]; L=[]
    for _ in range(random.randint(2,12)):
        qt=D(random.randint(1,40)); pr=D(random.randint(150,90000))/100; L.append([random.choice(ITEMS),qt,pr,random.choice([19,19,19,7]),q(qt*pr)])
    if e=='negative_price': L[0][2]=-D('1.00'); L[0][4]=q(L[0][1]*L[0][2]); L.append(['Fracht',D(40),D('900.00'),19,D('36000.00')])
    if e=='negative_pair': L[0][1]=-L[0][1]; L[0][2]=-L[0][2]
    by={}
    for l in L: by[l[3]]=by.get(l[3],0)+l[4]
    if e=='per_line_vat':
        while True:
            vt={r:sum(q(l[4]*r/100) for l in L if l[3]==r) for r in by}
            if vt!={r:q(n*D(r)/100) for r,n in by.items()}: break
            l=random.choice(L); l[2]+=D('0.07'); l[4]=q(l[1]*l[2]); by={}
            for l in L: by[l[3]]=by.get(l[3],0)+l[4]
    else: vt={r:q(n*D(r)/100) for r,n in by.items()}
    net=sum(by.values()); gr=net+sum(vt.values()); v=vid(); truth=dict(net=net,gross=gr,n=len(L),vat=v)
    if e=='wrong_total': gr+=D('9.00')
    if e=='wrong_line': L[0][4]+=D('1.00')
    if e=='bad_vat_id': v=v[:-1]+str((int(v[-1])+1)%10)
    if e=='swapped_rate': L[0][3]=7 if L[0][3]==19 else 19
    f=f'{H}/out/{i:03d}.pdf'; c=canvas.Canvas(f); c.setFont('Helvetica',9); y=800
    def w(*cells):
        nonlocal y
        for x,s in cells: c.drawString(x,y,s)
        y-=14
    w((50,'Absender: Muster Technik GmbH')); w((50,'Anschrift: Werkstr. 5, 70173 Stuttgart')); w((50,'USt-IdNr.: '+v)); y-=14
    w((50,'An: Beispiel & Söhne KG')); w((50,'Adresse: Hauptstr. 12, 04109 Leipzig' if e!='foreign_buyer' else 'Adresse: 5 Rue de Rivoli, 75001 Paris'))
    if e=='foreign_buyer': w((50,'Frankreich'))
    if e=='foreign_vat': w((50,'USt-IdNr. Kunde: ATU12345678'))
    if e!='no_currency': w((50,'Alle Beträge in '+('USD' if e=='usd' else 'EUR')))
    if e=='two_currencies': w((50,'Alle Beträge in CHF'))
    y-=14
    date='Datum ' if lay=='B' else 'Rechnungsdatum: '
    w((50,('Beleg-Nr. ' if lay=='B' else 'Rechnungsnummer: ')+f'RE-2027-{i:04d}')); w((50,date+('' if e=='no_date' else '15.01.2027'))); w((50,'Leistungsdatum: '+('' if e=='no_delivery' else '12.01.2027'))); y-=14
    w(*([(50,'Pos'),(90,'Bezeichnung'),(300,'Menge'),(360,'Preis'),(430,'USt'),(490,'Netto')] if lay=='A' else [(50,'Menge'),(110,'Artikel'),(320,'USt'),(380,'Einzelpreis'),(490,'Netto')]))
    for k,l in enumerate(L,1):
        qs=de(l[1]) if not(e=='smudged_qty' and k==1) else '1O,0O'; r=f'{l[3]} %'
        w(*([(50,str(k)),(90,l[0]),(300,qs),(360,de(l[2])),(430,r),(490,de(l[4],3 if e=='three_decimals' else 2))] if lay=='A' else [(50,qs),(110,l[0]),(320,r),(380,de(l[2])),(490,de(l[4],3 if e=='three_decimals' else 2))]))
        if e=='wrapped_name' and k==1: w((90 if lay=='A' else 110,'inkl. Anfahrt und Kleinteile'))
    y-=14; w((300,'Nettosumme' if lay=='A' else 'Summe netto'),(490,de(net)))
    for r,a in vt.items(): w((300,f'zzgl. {r} % USt' if lay=='A' else f'MwSt {r} %'),(490,de(a)))
    w((300,'Gesamtbetrag' if lay=='A' else 'Zahlbetrag'),(490,de(gr)))
    if e!='no_terms': w((50,'Zahlung: 14 Tage netto'))
    if e=='chf_total': w((50,'Zu zahlen: CHF '+de(gr)))
    x={'discount':'2 % Skonto bei Zahlung in 7 Tagen','reverse_charge':'Steuerschuldnerschaft des Leistungsempfängers','credit_note':'Gutschrift'}.get(e)
    if x: w((50,x))
    c.save(); return f,lay,e,truth
xs=sys.argv[1]
rules=lambda x:failed_rules(x.encode(),xs)
res=collections.Counter(); bad=[]; t0=time.time(); why=collections.defaultdict(collections.Counter)
for i in range(N+EXTRA):
    f,lay,e,tr=make(i)
    try:
        L=A if lay=='A' else B; d=check(parse(text(f),L)); z=f.replace('.pdf','_zf.pdf'); x=convert(f,L,z,xs).decode(); fa=rules(x)
        if d['delivery']!='20270112' or d['terms']!='14 Tage netto' or x.count('20270112')!=1: bad.append((i,e,'date or terms'))
        if d['net']!=tr['net'] or d['gross']!=tr['gross'] or len(d['lines'])!=tr['n'] or d['vat']!=tr['vat']: bad.append((i,e,'wrong data issued'))
        if fa: bad.append((i,e,fa[:3]))
        k='issued'
    except Hold as h: k='held'; why[e][re.sub(r'[\d.,]+','#',str(h))]+=1
    res[(e,k)]+=1
print('rule file',os.path.basename(xs),'| seconds per invoice',round((time.time()-t0)/(N+EXTRA),3))
for k,v in sorted(res.items()): print(k,v,dict(why[k[0]]) if k[1]=='held' else '')
print('problems',len(bad),bad[:6])
# the rule file is required: without it, or with a changed one, nothing may be issued
f,lay,e,tr=make(0); o=H+'/out/must_not_exist.pdf'; import tempfile
ch=tempfile.mkdtemp()+'/rules.xslt'; open(ch,'wb').write(open(xs,'rb').read()+b'\n')
for p in ('missing.xslt',ch):
    try: convert(f,A,o,p); bad.append('issued without official rules')
    except Hold as h: print('control rule file:',h)
if os.path.exists(o): bad.append('file written although held')
# negative control: does the official rule set notice a broken sum and a per-line VAT cent?
f,lay,e,tr=make(0); d=check(parse(text(f),A)); x=xml(d)
print('control clean',rules(x),'| gross+1',rules(x.replace(f'<ram:GrandTotalAmount>{d["gross"]}',f'<ram:GrandTotalAmount>{d["gross"]+1}')))
r0=list(d['vatc'])[0]; d2=dict(d); d2['vatc']=dict(d['vatc']); d2['vatc'][r0]+=D('0.50'); d2['tax']=d['tax']+D('0.50'); d2['gross']=d['gross']+D('0.50'); print('control VAT +0.50 with matching totals',rules(xml(d2)))

want=lambda e:'issued' if e=='none' else 'held'
ok=not bad and all(k==want(e) for e,k in res) and sum(res.values())==N+EXTRA
print('RESULT','ok' if ok else 'FAILED'); sys.exit(not ok)
