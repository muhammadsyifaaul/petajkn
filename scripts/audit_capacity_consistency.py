import urllib.request
import json

def check_consistency():
    print("=== AUDIT KONSISTENSI DATA FASILITAS DI PRODUKSI ===")
    
    # 1. /api/faskes/hospitals
    res = urllib.request.urlopen('https://petajkn.com/api/faskes/hospitals')
    hosps = json.loads(res.read().decode('utf-8'))
    hosp_map = {h['code']: h for h in hosps}
    
    # 2. Recommendations
    req = urllib.request.Request(
        'https://petajkn.com/api/faskes/recommendations',
        data=json.dumps({
            'fktp_code': 'FKTP-KDS-01',
            'service_code': 'POLI_JANTUNG',
            'referral_type': 'RAWAT_JALAN'
        }).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    res = urllib.request.urlopen(req)
    recs = json.loads(res.read().decode('utf-8'))
    rec_map = {r['hospital']['code']: r for r in recs}
    
    # 3. Simulation catalog
    res = urllib.request.urlopen('https://petajkn.com/api/siranap/simulation-catalog?regency=Kabupaten%20Kudus')
    cat = json.loads(res.read().decode('utf-8'))
    cat_map = {item.get('hospital_code'): item for item in cat.get('items', [])}
    
    for code, h in hosp_map.items():
        print(f"\n--- Hospital: {code} ({h['name']}) ---")
        h_bor = h.get('bor')
        h_occ = h.get('occupied_beds')
        h_tot = h.get('total_beds')
        print(f"  [Hospitals API] BOR: {h_bor}%, TT: {h_occ}/{h_tot}, Quota: {h.get('quota_remaining')}")
        
        if code in rec_map:
            r = rec_map[code]
            rb_bor = r['breakdown'].get('bor')
            rb_quo = r['breakdown'].get('quota_remaining')
            print(f"  [Recs Breakdown] BOR: {rb_bor}%, Quota: {rb_quo}")
            if h_bor != rb_bor:
                print(f"  [DISCREPANCY] Hospitals BOR ({h_bor}) != Recs BOR ({rb_bor})")
            else:
                print(f"  [MATCH] BOR is consistent between Hospitals and Recs: {h_bor}%")
                
        if code in cat_map:
            c = cat_map[code]
            c_bor = c.get('bor')
            c_occ = c.get('occupied_beds')
            c_tot = c.get('total_beds')
            print(f"  [Catalog API] BOR: {c_bor}%, TT: {c_occ}/{c_tot}")
            if h_bor != c_bor or h_occ != c_occ or h_tot != c_tot:
                print(f"  [DISCREPANCY] Catalog values differ from Hospital values!")
                print(f"    Hospital: {h_occ}/{h_tot} ({h_bor}%) vs Catalog: {c_occ}/{c_tot} ({c_bor}%)")
            else:
                print(f"  [MATCH] Catalog matches Hospital values 100%!")

if __name__ == '__main__':
    check_consistency()
