"""python tests/test_corpus.py path/to/ZUGFeRD-corpus : read real layouts, compare with the XML embedded in each PDF.
The corpus uses invented VAT IDs, so only the VAT ID check digit is switched off here."""
import sys,os,glob,collections,logging,hashlib
logging.disable(50); H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/..']
import einv,facturx
from decimal import Decimal as D
from lxml import etree
from layouts_corpus import ALL,MARK,DEV,LOOKED
einv.vat_ok=lambda v:True; seen=set(); C=collections.Counter(); wrong=[]; v=len(sys.argv)>2
for f in sorted(glob.glob(sys.argv[1]+'/**/*.pdf',recursive=True)):
    h=hashlib.sha256(open(f,'rb').read()).hexdigest()
    if h in seen: continue
    seen.add(h)
    try: x=etree.fromstring(facturx.get_xml_from_pdf(open(f,'rb').read(),check_xsd=False)[1])
    except Exception: continue
    t=einv.text(f); k=next((k for k in ALL if MARK[k] in t),None)
    if not k: C['other layout, no template']+=1; continue
    b=os.path.basename(f); g='template file' if b in DEV else 'looked at' if b in LOOKED else 'other'
    try: d=einv.check(einv.parse(t,ALL[k]))
    except einv.Hold as e: C[k,g,'held']+=1; v and print('held',k,os.path.basename(f),'|',e); continue
    q=lambda *n:x.xpath('//'+'/'.join(f'*[local-name()="{i}"]' for i in n)+'/text()')
    S='SpecifiedTradeSettlementHeaderMonetarySummation' if q('SpecifiedTradeSettlementHeaderMonetarySummation','GrandTotalAmount') else 'SpecifiedTradeSettlementMonetarySummation'
    got=dict(no=d['no'],net=d['net'],tax=d['tax'],gross=d['gross'],date=d['date'],vat=d['vat'],lines=sorted((l['qty'],l['net']) for l in d['lines']),seller=d['seller'],city=d['baddr'][2])
    w=dict(no=q('ExchangedDocument','ID')[:1] or q('HeaderExchangedDocument','ID')[:1],net=q(S,'TaxBasisTotalAmount'),tax=q(S,'TaxTotalAmount'),gross=q(S,'GrandTotalAmount'),date=q('IssueDateTime','DateTimeString'),vat=q('SellerTradeParty','SpecifiedTaxRegistration','ID'),seller=q('SellerTradeParty','Name'),city=q('BuyerTradeParty','PostalTradeAddress','CityName'))
    bad=[]
    for a in w:
        if not w[a]: continue
        ok=any(D(y)==got[a] for y in w[a]) if a in('net','tax','gross') else got[a] in [' '.join(y.split()) for y in w[a]]
        if not ok: bad.append((a,str(got[a]),w[a][:2]))
    lx=[]
    for l in x.xpath('//*[local-name()="IncludedSupplyChainTradeLineItem"]'):
        n=l.xpath('.//*[local-name()="BilledQuantity"]/text()'); m=l.xpath('.//*[local-name()="LineTotalAmount"]/text()')
        c=l.xpath('.//*[local-name()="NetPriceProductTradePrice"]/*[local-name()="ChargeAmount"]/text()')
        # some old corpus files store line totals including VAT; quantity x net price is accepted too
        if n and m: lx.append((D(n[0]),{D(m[0])}|({einv.q(D(n[0])*D(c[0]))} if c else set())))
    pool=list(lx); hit=0
    for a,b in got['lines']:
        i=next((i for i,y in enumerate(pool) if y[0]==a and b in y[1]),None)
        if i is not None: pool.pop(i); hit+=1
    if lx and (pool or hit!=len(got['lines'])): bad.append(('lines',len(got['lines']),len(lx)))
    C[k,g,'WRONG' if bad else 'read correctly']+=1
    if bad: wrong.append((os.path.basename(f),bad))
for a,b in sorted(C.items(),key=str): print(b,a)
for w in wrong: print('WRONG',w)
sys.exit(bool(wrong))
