# Reference prices (референт нархлар) of BAYAN MEDICAL medicines → refprice.json for the site.
# Source: the Ministry's register at https://mpa.uz/ru/reference-prices, read in a browser in Uzbekistan
# (api.mpa.uz/drug-catalog-api/v1/referent-price/all?date=DD.MM.YYYY&page=0&size=500&manufacturer=BAYAN).
# The register has no barcodes, so each catalog GTIN is matched by trade name, pack count (№N), ampoule volume,
# strength and the РУ number; a GTIN whose candidates still differ in price gets no price rather than a guess.
# Usage: python3 make-refprice.py <register.json> <register date YYYY-MM-DD> [out]
import json, re, sys
src, day = sys.argv[1], sys.argv[2]
dst = sys.argv[3] if len(sys.argv) > 3 else 'refprice.json'
reg = json.load(open(src, encoding='utf-8'))
cat = json.load(open('catalog.json', encoding='utf-8'))['catalog']
page = open('index.html', encoding='utf-8').read()
RU = json.loads(re.search(r"const RU_FROM = '[^']*', RU = (\{.*?\});", page).group(1).replace("'", '"'))

CYR = dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюяўқғҳ', ['a','b','v','g','d','e','yo','j','z','i','y','k','l','m','n','o','p','r','s','t','u','f','x','ts','ch','sh','sh','','i','','e','yu','ya','o','q','g','h']))
def key(t):
    t = ''.join(CYR.get(c, c) for c in str(t or '').lower())
    t = t.replace('x', 'ks').replace('c', 'k').replace('q', 'k').replace('w', 'v')
    return re.sub(r'[^a-z0-9]', '', t)
def norm(t):
    t = str(t or '').lower().replace(',', '.')
    t = re.sub(r'(\d)\s+(?=[a-zа-яё%])', r'\1', t)
    return re.sub(r'\s+', ' ', t)
def cat_n(pack):
    p = norm(pack)
    m = re.search(r'(\d+)\s*(?:[а-я]+(?:ых|ая|ые|ой)\s+)?(?:ампул|флакон|шприц|таблет|капсул|пакет|саше|туб|суппозитор|комплект)', p) \
        or re.search(r'(?:ампул[а-я]*|флакон[а-я]*)\s+(?:[\d.]+(?:мл|мг)\s+)?(\d+)шт', p)
    return int(m.group(1)) if m else 1
def vol(t):
    m = re.findall(r'(\d+(?:\.\d+)?)мл', norm(t))
    return float(m[-1]) if m else None
def dose(t):
    t = norm(t)
    m = re.search(r'(\d+(?:\.\d+)?)%', t)
    if m: return '%' + str(float(m.group(1)))
    m = re.search(r'(\d+(?:\.\d+)?)(мг|г)(?![а-я])', t)
    if m: return str(float(m.group(1)) * (1000 if m.group(2) == 'г' else 1))
    return None
reg_n = lambda s: int((re.search(r'№\s*(\d+)', s) or [0, 1])[1])
reg_key = lambda s: re.sub(r'\D', '', s or '')

rows, by, amb = [], {}, []
for x in reg:
    rows.append([x['id'], x['tm'], x['name'], x['reg'], x['base'], x['price'], x['whole'], x['retail']])
for r in cat:
    names = {key(r[1]), key(r[2])}
    c = [i for i, x in enumerate(reg) if key(re.sub(r'[.®]+$', '', x['tm'])) in names and reg_n(x['name']) == cat_n(r[4])]
    v, d, ru = vol(r[4]) or vol(r[3]), dose(r[3]), RU.get((r[2] or '').lower()) or RU.get((r[1] or '').lower())
    for f in (lambda x: vol(x['name']) == v, lambda x: dose(x['name']) == d,
              lambda x: ru and reg_key(x['reg']).startswith(reg_key(ru[0]))):
        if len(c) > 1:
            c2 = [i for i in c if f(reg[i])]
            if c2: c = c2
    if not c: continue
    if len({(reg[i]['price'], reg[i]['retail']) for i in c}) > 1:
        # kept as a list: the page picks the one whose РУ number matches the product's Asl Belgisi card, else shows none
        amb.append(r[0] + ' ' + r[2] + ': ' + ' | '.join(f"{reg[i]['name']} ({reg[i]['reg']}) = {reg[i]['price']}" for i in c)); by[r[0]] = c; continue
    by[r[0]] = c[0]
out = {'date': day, 'uploaded': max(x['up'] for x in reg), 'src': 'https://mpa.uz/ru/reference-prices',
       'cols': ['drugId', 'trademark', 'name', 'reg', 'base', 'price', 'wholesale', 'retail'], 'rows': rows, 'by': by}
json.dump(out, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'{len(rows)} register rows, {len(by) - len(amb)} of {len(cat)} catalog GTINs priced, {len(amb)} more need the РУ number (candidates differ):')
print('\n'.join(amb))
