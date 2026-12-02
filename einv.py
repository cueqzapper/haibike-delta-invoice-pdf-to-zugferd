"""Text-PDF invoice -> checked EN 16931 CII XML inside a PDF/A-3 file. Holds anything that does not add up."""
import datetime,os,re,subprocess,sys,tempfile
from decimal import Decimal as D, ROUND_HALF_UP
from xml.sax.saxutils import escape as X
q=lambda v:v.quantize(D('0.01'),ROUND_HALF_UP)
REFUSE=r'Gutschrift|Stornorechnung|Rabatt|Skonto|Abschlag|Anzahlung|§ ?13b|Steuerschuldnerschaft'
class Hold(Exception): pass
def num(s):
    s=s.strip()
    if not re.fullmatch(r'-?\d{1,3}(\.\d{3})*,\d{2,4}|-?\d+,\d{2,4}|-?\d+',s): raise Hold('number not readable: '+s)
    return D(s.replace('.','').replace(',','.'))
def text(pdf): return subprocess.run(['pdftotext','-layout',pdf,'-'],capture_output=True,text=True,check=True).stdout
def one(p,t,what):
    m=re.findall(p,t,re.M)
    if len(m)!=1: raise Hold(f'{what}: found {len(m)} times')
    return m[0].strip() if isinstance(m[0],str) else m[0]
def parse(t,L):
    d={k:one(L[k],t,k) for k in('no','date','delivery','terms','vat','seller','saddr','buyer','baddr')}
    if re.search(L.get('refuse',REFUSE),t,re.I): raise Hold('credit note, discount, reverse charge or prepayment: not supported')
    for k in('date','delivery'):
        try: d[k]=datetime.datetime.strptime(d[k],'%d.%m.%Y').strftime('%Y%m%d')
        except ValueError: raise Hold(k+' is not a real date')
    d['lines']=[]
    for m in re.finditer(L['line'],t,re.M):
        g=m.groupdict(); d['lines'].append(dict(name=g['name'].strip(),qty=num(g['qty']),price=num(g['price']),rate=num(g['rate']),net=num(g['net'])))
    a=t.find(L['start']); b=t.find(L['end'])
    if a<0 or b<a: raise Hold('line table not found')
    a+=len(L['start'])
    body=[x for x in t[a:b].splitlines()[1:] if x.strip()]
    if not d['lines'] or len(body)!=len(d['lines']): raise Hold(f"line count: {len(body)} text rows, {len(d['lines'])} read")
    d['p_net']=num(one(L['net'],t,'net')); d['p_gross']=num(one(L['gross'],t,'gross'))
    vl=re.findall(L['vatline'],t,re.M); d['p_vat']={num(r):num(v) for r,v in vl}
    if len(vl)!=len(d['p_vat']): raise Hold('VAT rate printed twice')
    return d
def vat_ok(v):
    if not re.fullmatch(r'DE\d{9}',v): return False
    p=10
    for c in v[2:10]:
        s=(int(c)+p)%10 or 10; p=2*s%11
    return (11-p)%10==int(v[10])
def check(d):
    if not vat_ok(d['vat']): raise Hold('seller VAT ID fails its check digit')
    by={}
    for i,l in enumerate(d['lines'],1):
        if l['rate'] not in (D(7),D(19)): raise Hold(f'line {i}: VAT rate is not 7 or 19')
        if q(l['qty']*l['price'])!=l['net']: raise Hold(f'line {i}: qty x price != printed net')
        by[l['rate']]=by.get(l['rate'],D(0))+l['net']
    net=sum(by.values()); vat={r:q(n*r/100) for r,n in by.items()}
    if net!=d['p_net']: raise Hold(f"net sum {net} != printed {d['p_net']}")
    if vat!=d['p_vat']: raise Hold('VAT per rate differs from print')
    if net+sum(vat.values())!=d['p_gross']: raise Hold('gross total differs from print')
    d.update(by=by,vatc=vat,net=net,tax=sum(vat.values()),gross=d['p_gross']); return d
def party(tag,n,addr,vat=None):
    m=re.fullmatch(r'(.+), (\d{5}) (.+)',addr)
    if not m: raise Hold('address not readable')
    s,z,c=m.groups()
    r=f'<ram:SpecifiedTaxRegistration><ram:ID schemeID="VA">{vat}</ram:ID></ram:SpecifiedTaxRegistration>' if vat else ''
    return f'<ram:{tag}><ram:Name>{X(n)}</ram:Name><ram:PostalTradeAddress><ram:PostcodeCode>{z}</ram:PostcodeCode><ram:LineOne>{X(s)}</ram:LineOne><ram:CityName>{X(c)}</ram:CityName><ram:CountryID>DE</ram:CountryID></ram:PostalTradeAddress>{r}</ram:{tag}>'
def xml(d):
    L=''.join(f'<ram:IncludedSupplyChainTradeLineItem><ram:AssociatedDocumentLineDocument><ram:LineID>{i}</ram:LineID></ram:AssociatedDocumentLineDocument><ram:SpecifiedTradeProduct><ram:Name>{X(l["name"])}</ram:Name></ram:SpecifiedTradeProduct><ram:SpecifiedLineTradeAgreement><ram:NetPriceProductTradePrice><ram:ChargeAmount>{l["price"]}</ram:ChargeAmount></ram:NetPriceProductTradePrice></ram:SpecifiedLineTradeAgreement><ram:SpecifiedLineTradeDelivery><ram:BilledQuantity unitCode="C62">{l["qty"]}</ram:BilledQuantity></ram:SpecifiedLineTradeDelivery><ram:SpecifiedLineTradeSettlement><ram:ApplicableTradeTax><ram:TypeCode>VAT</ram:TypeCode><ram:CategoryCode>S</ram:CategoryCode><ram:RateApplicablePercent>{l["rate"]}</ram:RateApplicablePercent></ram:ApplicableTradeTax><ram:SpecifiedTradeSettlementLineMonetarySummation><ram:LineTotalAmount>{l["net"]}</ram:LineTotalAmount></ram:SpecifiedTradeSettlementLineMonetarySummation></ram:SpecifiedLineTradeSettlement></ram:IncludedSupplyChainTradeLineItem>' for i,l in enumerate(d['lines'],1))
    T=''.join(f'<ram:ApplicableTradeTax><ram:CalculatedAmount>{d["vatc"][r]}</ram:CalculatedAmount><ram:TypeCode>VAT</ram:TypeCode><ram:BasisAmount>{n}</ram:BasisAmount><ram:CategoryCode>S</ram:CategoryCode><ram:RateApplicablePercent>{r}</ram:RateApplicablePercent></ram:ApplicableTradeTax>' for r,n in d['by'].items())
    dt=f'<udt:DateTimeString format="102">{d["date"]}</udt:DateTimeString>'; dd=dt.replace(d["date"],d["delivery"])
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<rsm:CrossIndustryInvoice xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100" xmlns:ram="urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100" xmlns:udt="urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100"><rsm:ExchangedDocumentContext><ram:GuidelineSpecifiedDocumentContextParameter><ram:ID>urn:cen.eu:en16931:2017</ram:ID></ram:GuidelineSpecifiedDocumentContextParameter></rsm:ExchangedDocumentContext><rsm:ExchangedDocument><ram:ID>{X(d["no"])}</ram:ID><ram:TypeCode>380</ram:TypeCode><ram:IssueDateTime>{dt}</ram:IssueDateTime></rsm:ExchangedDocument><rsm:SupplyChainTradeTransaction>{L}<ram:ApplicableHeaderTradeAgreement>{party("SellerTradeParty",d["seller"],d["saddr"],d["vat"])}{party("BuyerTradeParty",d["buyer"],d["baddr"])}</ram:ApplicableHeaderTradeAgreement><ram:ApplicableHeaderTradeDelivery><ram:ActualDeliverySupplyChainEvent><ram:OccurrenceDateTime>{dd}</ram:OccurrenceDateTime></ram:ActualDeliverySupplyChainEvent></ram:ApplicableHeaderTradeDelivery><ram:ApplicableHeaderTradeSettlement><ram:InvoiceCurrencyCode>EUR</ram:InvoiceCurrencyCode>{T}<ram:SpecifiedTradePaymentTerms><ram:Description>{X(d["terms"])}</ram:Description></ram:SpecifiedTradePaymentTerms><ram:SpecifiedTradeSettlementHeaderMonetarySummation><ram:LineTotalAmount>{d["net"]}</ram:LineTotalAmount><ram:TaxBasisTotalAmount>{d["net"]}</ram:TaxBasisTotalAmount><ram:TaxTotalAmount currencyID="EUR">{d["tax"]}</ram:TaxTotalAmount><ram:GrandTotalAmount>{d["gross"]}</ram:GrandTotalAmount><ram:DuePayableAmount>{d["gross"]}</ram:DuePayableAmount></ram:SpecifiedTradeSettlementHeaderMonetarySummation></ram:ApplicableHeaderTradeSettlement></rsm:SupplyChainTradeTransaction></rsm:CrossIndustryInvoice>'''

def pdfa3(src,dst,gs='/usr/share/ghostscript'):
    """Embed fonts and colour profile with the installed Ghostscript."""
    icc=gs+'/iccprofiles/srgb.icc'; ps=re.sub(r'^/ICCProfile \(.*?\)',lambda m:f'/ICCProfile ({icc})',open(gs+'/lib/PDFA_def.ps').read(),flags=re.M)
    with tempfile.NamedTemporaryFile('w',suffix='.ps') as f:
        f.write(ps); f.flush()
        subprocess.run(['gs','-dPDFA=3','-dBATCH','-dNOPAUSE','-q','-sDEVICE=pdfwrite','-sColorConversionStrategy=RGB','-dPDFACompatibilityPolicy=1','--permit-file-read='+gs+'/iccprofiles/','-sOutputFile='+dst,f.name,src],check=True,capture_output=True)
def convert(pdf,layout,out):
    """Write the hybrid invoice to out, or raise Hold and write nothing."""
    import facturx
    x=xml(check(parse(text(pdf),layout))).encode()
    with tempfile.TemporaryDirectory() as t:
        a=t+'/a.pdf'; pdfa3(pdf,a); b=facturx.generate_from_binary(open(a,'rb').read(),x,flavor='factur-x',level='en16931',check_xsd=True)
        if ' '.join(text(a).split())!=' '.join(text(pdf).split()): raise Hold('visible text changed during PDF/A conversion')
    with open(out,'wb') as f: f.write(b)
    return x
if __name__=='__main__':
    import json
    if len(sys.argv)!=4: sys.exit('usage: einv.py invoice.pdf layout.json out.pdf')
    try: convert(sys.argv[1],json.load(open(sys.argv[2])),sys.argv[3]); print('issued',sys.argv[3])
    except Hold as h: print('HELD:',h); sys.exit(2)
