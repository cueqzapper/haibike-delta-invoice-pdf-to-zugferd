"""Templates for layouts of the public ZUGFeRD corpus. Written from four files only:
EN16931_Einfach.pdf (viewer), zugferd_2p0_BASIC_Taxifahrt.pdf and zugferd_2p0_BASIC_Einfach.pdf (viewer2), MustangGnuaccountingBeispielRE-20140522_501.pdf (gnu)."""
N=r'-?[\d.]*\d(?:,\d+)?'; P=r'^\s*Seite \d|^Beispiel-Rechnungen|getLineTradeAgreementBruttopreis|^\s*Pos |Art-Nr|\(Art\)'
ADR=r'%s(?:.*\n)+?\s+Name: +.+\n(?:.*\n){0,2}?\s+Anschrift: +(.+)\n\s+DE (\d{5}) (.+)'
VIEWER=dict(currency=r'Währung: +(\S+)',no=r'^\s+Handelsrechnung \(380\) Nr\. (\S+) vom',date=r'^\s+Handelsrechnung \(380\) Nr\. \S+ vom (\S+)',delivery=r'Liefer- und Leistungsdatum: +(\S+)',
 terms=r'Fälligkeit +Teilzahlung\n\s*(\S.*)',vat=r'USt\.-Id\.-Nr\.: +(\S+)',seller=r'^\s+Verkäufer\n(?:.*\n)*?\s+Name: +(.+)',saddr=ADR%r'^\s+Verkäufer\n',
 buyer=r'^\s+Käufer/Leistungsempfänger\n(?:.*\n)*?\s+Name: +(.+)',baddr=ADR%r'^\s+Käufer/Leistungsempfänger\n',start='Positionsdaten',end='Umsatzsteueraufschlüsselung',wrapped=True,ignore=P,
 line=r'^\s{1,8}\d+ +(?:\S+ {2,})?(?P<name>\S.*?) {2,}(?P<price>'+N+r') +(?P<qty>'+N+r')(?: (?P<unit>[^\s\d]+))? +(?P<rate>\d+) ?%\s*\n(?: *\S+)? {20,}(?P<net>'+N+r')\s*$',
 net=r'Rechnungssumme ohne USt\. +('+N+')',vatline=r'Umsatzsteuer \(S ?\) +'+N+r' +(\d+) +('+N+')',gross=r'Bruttosumme +('+N+')',refuse=r'Gutschrift|Rechnungskorrektur|§ ?13b|Steuerschuldnerschaft|Gesamtbetrag der (?:Zuschläge|Abschläge) +-?(?!0,)[\d.]+,|Erhaltene Anzahlungen +-?(?!0,00)[\d.]+,')
VIEWER2=dict(VIEWER,currency=r'Rechnungswährung +: (\S+)',no=r'^Handelsrechnung Nr\. (\S+) vom',date=r'^Handelsrechnung Nr\. \S+ vom (\S+)',delivery=r'Liefer- und Leistungsdatum +: (\S+)',vat=r'USt\.-Id\.-Nr\. : (\S+)',
 seller=r'^Verkäufer:\n+(.+)',saddr=r'^Verkäufer:\n+.+\n(?:.+\n)??(.+)\nDE (\d{5}) (.+)',buyer=r'^Käufer/Leistungsempfänger:\n+(.+)',baddr=r'^Käufer/Leistungsempfänger:\n+.+\n(?:.+\n)??(.+)\nDE (\d{5}) (.+)',
 start='Pos  ',end='Zahlungsbedingungen:',ignore=r'Art-Nr|\(Art\)|^\s*Seite \d',line=r'^\s{0,4}\d+ {2,}(?P<name>\S.*?) {2,}(?P<price>'+N+r') +(?P<qty>'+N+r')(?: (?P<unit>[^\s\d]+))? +(?P<rate>\d+) ?% +(?P<net>'+N+r')\s*$',vatline=r'Umsatzsteuer \(S\) +'+N+r' +(\d+) +('+N+')')
GNU=dict(currency=r'\d,\d\d (\S+)\s*$',no=r'^Rechnung # (\S+) vom',date=r'^Rechnung # \S+ vom (\S+)',delivery_is_invoice_date=True,terms=r'^(Bitte überweisen Sie bis zum \S+?):',vat=r'USt-ID: (\S+)',
 seller=r'^\s{0,12}(\S.*?) +● ',saddr=r'● +(.+?) +● +(\d{5}) (.+?) {2,}',buyer=r'● +\d{5} .+\n\s+(\S.*?)(?: {2,}.*)?\n',baddr=r'● +\d{5} .+\n(?:.*\n){1,4}?\s{2,8}(\S.*\d)(?: {2,}.*)?\n(?:.*\n){0,3}?\s{2,8}(\d{5}) (.+)\n',
 start='#  ',end='Summe netto',wrapped=True,line=r'^(?P<qty>'+N+r') {2,}(?P<name>\S.*?) {2,}(?P<rate>\d+)% +(?P<price>'+N+r') € +(?P<net>'+N+r') €\s*$',net=r'Summe netto: ('+N+')',vattotal=r'Zuzügl\. USt: ('+N+')',gross=r'Summe inkl\. USt: ('+N+')')
ALL=dict(viewer=VIEWER,viewer2=VIEWER2,gnu=GNU); MARK=dict(viewer='Positionsdaten',viewer2='Stylesheet zur Lesbarmachung',gnu='Powered by GnuAccounting')
# files whose text I had looked at while writing the templates, although no template is based on them
LOOKED=tuple(p+n+'.pdf' for p in ('EN16931_','zugferd_2p0_EN16931_') for n in ('Rabatte','Reisekostenabrechnung','Elektron'))
DEV=('EN16931_Einfach.pdf','zugferd_2p0_BASIC_Taxifahrt.pdf','zugferd_2p0_BASIC_Einfach.pdf','MustangGnuaccountingBeispielRE-20140522_501.pdf')
