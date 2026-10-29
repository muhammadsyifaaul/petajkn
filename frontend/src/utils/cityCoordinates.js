/**
 * PETA-JKN Built-in Administrative Centroid Coordinates
 * 
 * Provides fallback coordinates for Indonesian administrative areas (all 38 provinces
 * and key regencies/cities) when Google Maps Geocoding API is not enabled or fails.
 * 
 * Coordinates represent approximate administrative centers (centroids / city centers).
 * These coordinates are advisory and used exclusively to sort nearest FKTP facilities.
 * They are NOT precision patient addresses and NOT the departure point for BPJS referrals.
 */

// All 38 Provinces of the Republic of Indonesia (Centroids / Capitals)
export const PROVINCIAL_CAPITALS = {
  'aceh': { lat: 5.5483, lng: 95.3238, name: 'Aceh', capital: 'Kota Banda Aceh' },
  'sumatera utara': { lat: 3.5952, lng: 98.6722, name: 'Sumatera Utara', capital: 'Kota Medan' },
  'sumatera barat': { lat: -0.9471, lng: 100.4172, name: 'Sumatera Barat', capital: 'Kota Padang' },
  'riau': { lat: 0.5071, lng: 101.4478, name: 'Riau', capital: 'Kota Pekanbaru' },
  'jambi': { lat: -1.6101, lng: 103.6131, name: 'Jambi', capital: 'Kota Jambi' },
  'sumatera selatan': { lat: -2.9761, lng: 104.7754, name: 'Sumatera Selatan', capital: 'Kota Palembang' },
  'bengkulu': { lat: -3.8004, lng: 102.2655, name: 'Bengkulu', capital: 'Kota Bengkulu' },
  'lampung': { lat: -5.4500, lng: 105.2667, name: 'Lampung', capital: 'Kota Bandar Lampung' },
  'kepulauan bangka belitung': { lat: -2.1316, lng: 106.1169, name: 'Kepulauan Bangka Belitung', capital: 'Kota Pangkal Pinang' },
  'bangka belitung': { lat: -2.1316, lng: 106.1169, name: 'Kepulauan Bangka Belitung', capital: 'Kota Pangkal Pinang' },
  'kepulauan riau': { lat: 0.9167, lng: 104.4500, name: 'Kepulauan Riau', capital: 'Kota Tanjung Pinang' },
  'dki jakarta': { lat: -6.1818, lng: 106.8227, name: 'DKI Jakarta', capital: 'Kota Jakarta Pusat' },
  'jakarta': { lat: -6.1818, lng: 106.8227, name: 'DKI Jakarta', capital: 'Kota Jakarta Pusat' },
  'jawa barat': { lat: -6.9175, lng: 107.6191, name: 'Jawa Barat', capital: 'Kota Bandung' },
  'jawa tengah': { lat: -6.9667, lng: 110.4167, name: 'Jawa Tengah', capital: 'Kota Semarang' },
  'daerah istimewa yogyakarta': { lat: -7.7956, lng: 110.3695, name: 'D.I. Yogyakarta', capital: 'Kota Yogyakarta' },
  'di yogyakarta': { lat: -7.7956, lng: 110.3695, name: 'D.I. Yogyakarta', capital: 'Kota Yogyakarta' },
  'yogyakarta': { lat: -7.7956, lng: 110.3695, name: 'D.I. Yogyakarta', capital: 'Kota Yogyakarta' },
  'jawa timur': { lat: -7.2575, lng: 112.7521, name: 'Jawa Timur', capital: 'Kota Surabaya' },
  'banten': { lat: -6.1104, lng: 106.1640, name: 'Banten', capital: 'Kota Serang' },
  'bali': { lat: -8.6705, lng: 115.2126, name: 'Bali', capital: 'Kota Denpasar' },
  'nusa tenggara barat': { lat: -8.5833, lng: 116.1167, name: 'Nusa Tenggara Barat', capital: 'Kota Mataram' },
  'ntb': { lat: -8.5833, lng: 116.1167, name: 'Nusa Tenggara Barat', capital: 'Kota Mataram' },
  'nusa tenggara timur': { lat: -10.1772, lng: 123.6070, name: 'Nusa Tenggara Timur', capital: 'Kota Kupang' },
  'ntt': { lat: -10.1772, lng: 123.6070, name: 'Nusa Tenggara Timur', capital: 'Kota Kupang' },
  'kalimantan barat': { lat: -0.0263, lng: 109.3425, name: 'Kalimantan Barat', capital: 'Kota Pontianak' },
  'kalimantan tengah': { lat: -2.2161, lng: 113.9139, name: 'Kalimantan Tengah', capital: 'Kota Palangka Raya' },
  'kalimantan selatan': { lat: -3.3194, lng: 114.5908, name: 'Kalimantan Selatan', capital: 'Kota Banjarmasin' },
  'kalimantan timur': { lat: -0.5022, lng: 117.1536, name: 'Kalimantan Timur', capital: 'Kota Samarinda' },
  'kalimantan utara': { lat: 2.8375, lng: 117.3653, name: 'Kalimantan Utara', capital: 'Tanjung Selor' },
  'sulawesi utara': { lat: 1.4748, lng: 124.8428, name: 'Sulawesi Utara', capital: 'Kota Manado' },
  'sulawesi tengah': { lat: -0.8917, lng: 119.8707, name: 'Sulawesi Tengah', capital: 'Kota Palu' },
  'sulawesi selatan': { lat: -5.1477, lng: 119.4327, name: 'Sulawesi Selatan', capital: 'Kota Makassar' },
  'sulawesi tenggara': { lat: -3.9985, lng: 122.5126, name: 'Sulawesi Tenggara', capital: 'Kota Kendari' },
  'gorontalo': { lat: 0.5435, lng: 123.0568, name: 'Gorontalo', capital: 'Kota Gorontalo' },
  'sulawesi barat': { lat: -2.6770, lng: 118.8895, name: 'Sulawesi Barat', capital: 'Kota Mamuju' },
  'maluku': { lat: -3.6547, lng: 128.1906, name: 'Maluku', capital: 'Kota Ambon' },
  'maluku utara': { lat: 0.7904, lng: 127.3683, name: 'Maluku Utara', capital: 'Kota Ternate' },
  'papua': { lat: -2.5337, lng: 140.7181, name: 'Papua', capital: 'Kota Jayapura' },
  'papua barat': { lat: -0.8615, lng: 134.0620, name: 'Papua Barat', capital: 'Kabupaten Manokwari' },
  'papua selatan': { lat: -8.4991, lng: 140.4014, name: 'Papua Selatan', capital: 'Kabupaten Merauke' },
  'papua tengah': { lat: -3.3667, lng: 135.4833, name: 'Papua Tengah', capital: 'Kabupaten Nabire' },
  'papua pegunungan': { lat: -4.0994, lng: 138.9447, name: 'Papua Pegunungan', capital: 'Kabupaten Jayawijaya' },
  'papua barat daya': { lat: -0.8762, lng: 131.2558, name: 'Papua Barat Daya', capital: 'Kota Sorong' }
};

// Detailed Regencies and Major Municipalities across Indonesia
export const REGENCY_COORDINATES = {
  // --- DKI JAKARTA ---
  'jakarta pusat': { lat: -6.1818, lng: 106.8227, province: 'DKI Jakarta' },
  'kota jakarta pusat': { lat: -6.1818, lng: 106.8227, province: 'DKI Jakarta' },
  'kota administrasi jakarta pusat': { lat: -6.1818, lng: 106.8227, province: 'DKI Jakarta' },
  'jakarta selatan': { lat: -6.2615, lng: 106.8106, province: 'DKI Jakarta' },
  'kota jakarta selatan': { lat: -6.2615, lng: 106.8106, province: 'DKI Jakarta' },
  'kota administrasi jakarta selatan': { lat: -6.2615, lng: 106.8106, province: 'DKI Jakarta' },
  'jakarta barat': { lat: -6.1683, lng: 106.7588, province: 'DKI Jakarta' },
  'kota jakarta barat': { lat: -6.1683, lng: 106.7588, province: 'DKI Jakarta' },
  'kota administrasi jakarta barat': { lat: -6.1683, lng: 106.7588, province: 'DKI Jakarta' },
  'jakarta timur': { lat: -6.2250, lng: 106.9004, province: 'DKI Jakarta' },
  'kota jakarta timur': { lat: -6.2250, lng: 106.9004, province: 'DKI Jakarta' },
  'kota administrasi jakarta timur': { lat: -6.2250, lng: 106.9004, province: 'DKI Jakarta' },
  'jakarta utara': { lat: -6.1384, lng: 106.8640, province: 'DKI Jakarta' },
  'kota jakarta utara': { lat: -6.1384, lng: 106.8640, province: 'DKI Jakarta' },
  'kota administrasi jakarta utara': { lat: -6.1384, lng: 106.8640, province: 'DKI Jakarta' },
  'kepulauan seribu': { lat: -5.6122, lng: 106.5615, province: 'DKI Jakarta' },
  'kabupaten administrasi kepulauan seribu': { lat: -5.6122, lng: 106.5615, province: 'DKI Jakarta' },

  // --- JAWA TENGAH (Muria Raya, Semarang Raya, Solo Raya, dll) ---
  'kudus': { lat: -6.8048, lng: 110.8405, province: 'Jawa Tengah' },
  'kabupaten kudus': { lat: -6.8048, lng: 110.8405, province: 'Jawa Tengah' },
  'demak': { lat: -6.8944, lng: 110.6386, province: 'Jawa Tengah' },
  'kabupaten demak': { lat: -6.8944, lng: 110.6386, province: 'Jawa Tengah' },
  'pati': { lat: -6.7558, lng: 111.0379, province: 'Jawa Tengah' },
  'kabupaten pati': { lat: -6.7558, lng: 111.0379, province: 'Jawa Tengah' },
  'jepara': { lat: -6.5888, lng: 110.6684, province: 'Jawa Tengah' },
  'kabupaten jepara': { lat: -6.5888, lng: 110.6684, province: 'Jawa Tengah' },
  'grobogan': { lat: -7.0266, lng: 110.9174, province: 'Jawa Tengah' },
  'kabupaten grobogan': { lat: -7.0266, lng: 110.9174, province: 'Jawa Tengah' },
  'purwodadi': { lat: -7.0864, lng: 110.9157, province: 'Jawa Tengah' },
  'rembang': { lat: -6.7063, lng: 111.3414, province: 'Jawa Tengah' },
  'kabupaten rembang': { lat: -6.7063, lng: 111.3414, province: 'Jawa Tengah' },
  'blora': { lat: -6.9697, lng: 111.4184, province: 'Jawa Tengah' },
  'kabupaten blora': { lat: -6.9697, lng: 111.4184, province: 'Jawa Tengah' },
  'semarang': { lat: -6.9667, lng: 110.4167, province: 'Jawa Tengah' },
  'kota semarang': { lat: -6.9667, lng: 110.4167, province: 'Jawa Tengah' },
  'kabupaten semarang': { lat: -7.2186, lng: 110.4358, province: 'Jawa Tengah' },
  'ungaran': { lat: -7.1396, lng: 110.4039, province: 'Jawa Tengah' },
  'surakarta': { lat: -7.5755, lng: 110.8243, province: 'Jawa Tengah' },
  'kota surakarta': { lat: -7.5755, lng: 110.8243, province: 'Jawa Tengah' },
  'solo': { lat: -7.5755, lng: 110.8243, province: 'Jawa Tengah' },
  'sukoharjo': { lat: -7.6833, lng: 110.8333, province: 'Jawa Tengah' },
  'kabupaten sukoharjo': { lat: -7.6833, lng: 110.8333, province: 'Jawa Tengah' },
  'klaten': { lat: -7.7058, lng: 110.6033, province: 'Jawa Tengah' },
  'kabupaten klaten': { lat: -7.7058, lng: 110.6033, province: 'Jawa Tengah' },
  'boyolali': { lat: -7.5333, lng: 110.5961, province: 'Jawa Tengah' },
  'kabupaten boyolali': { lat: -7.5333, lng: 110.5961, province: 'Jawa Tengah' },
  'karanganyar': { lat: -7.5964, lng: 110.9511, province: 'Jawa Tengah' },
  'kabupaten karanganyar': { lat: -7.5964, lng: 110.9511, province: 'Jawa Tengah' },
  'wonogiri': { lat: -7.8167, lng: 110.9264, province: 'Jawa Tengah' },
  'kabupaten wonogiri': { lat: -7.8167, lng: 110.9264, province: 'Jawa Tengah' },
  'sragen': { lat: -7.4278, lng: 111.0222, province: 'Jawa Tengah' },
  'kabupaten sragen': { lat: -7.4278, lng: 111.0222, province: 'Jawa Tengah' },
  'kendal': { lat: -6.9247, lng: 110.2036, province: 'Jawa Tengah' },
  'kabupaten kendal': { lat: -6.9247, lng: 110.2036, province: 'Jawa Tengah' },
  'batang': { lat: -6.9114, lng: 109.7300, province: 'Jawa Tengah' },
  'kabupaten batang': { lat: -6.9114, lng: 109.7300, province: 'Jawa Tengah' },
  'pekalongan': { lat: -6.8886, lng: 109.6753, province: 'Jawa Tengah' },
  'kota pekalongan': { lat: -6.8886, lng: 109.6753, province: 'Jawa Tengah' },
  'kabupaten pekalongan': { lat: -7.0319, lng: 109.6272, province: 'Jawa Tengah' },
  'pemalang': { lat: -6.8942, lng: 109.3808, province: 'Jawa Tengah' },
  'kabupaten pemalang': { lat: -6.8942, lng: 109.3808, province: 'Jawa Tengah' },
  'tegal': { lat: -6.8694, lng: 109.1402, province: 'Jawa Tengah' },
  'kota tegal': { lat: -6.8694, lng: 109.1402, province: 'Jawa Tengah' },
  'kabupaten tegal': { lat: -7.0000, lng: 109.1333, province: 'Jawa Tengah' },
  'brebes': { lat: -6.8703, lng: 109.0436, province: 'Jawa Tengah' },
  'kabupaten brebes': { lat: -6.8703, lng: 109.0436, province: 'Jawa Tengah' },
  'magelang': { lat: -7.4706, lng: 110.2178, province: 'Jawa Tengah' },
  'kota magelang': { lat: -7.4706, lng: 110.2178, province: 'Jawa Tengah' },
  'kabupaten magelang': { lat: -7.5667, lng: 110.2167, province: 'Jawa Tengah' },
  'salatiga': { lat: -7.3305, lng: 110.5084, province: 'Jawa Tengah' },
  'kota salatiga': { lat: -7.3305, lng: 110.5084, province: 'Jawa Tengah' },
  'banyumas': { lat: -7.5147, lng: 109.2944, province: 'Jawa Tengah' },
  'kabupaten banyumas': { lat: -7.5147, lng: 109.2944, province: 'Jawa Tengah' },
  'purwokerto': { lat: -7.4243, lng: 109.2302, province: 'Jawa Tengah' },
  'cilacap': { lat: -7.7279, lng: 109.0059, province: 'Jawa Tengah' },
  'kabupaten cilacap': { lat: -7.7279, lng: 109.0059, province: 'Jawa Tengah' },
  'purworejo': { lat: -7.7144, lng: 110.0089, province: 'Jawa Tengah' },
  'kabupaten purworejo': { lat: -7.7144, lng: 110.0089, province: 'Jawa Tengah' },
  'kebumen': { lat: -7.6686, lng: 109.6525, province: 'Jawa Tengah' },
  'kabupaten kebumen': { lat: -7.6686, lng: 109.6525, province: 'Jawa Tengah' },
  'wonosobo': { lat: -7.3639, lng: 109.9000, province: 'Jawa Tengah' },
  'kabupaten wonosobo': { lat: -7.3639, lng: 109.9000, province: 'Jawa Tengah' },
  'temanggung': { lat: -7.3167, lng: 110.1667, province: 'Jawa Tengah' },
  'kabupaten temanggung': { lat: -7.3167, lng: 110.1667, province: 'Jawa Tengah' },
  'banjarnegara': { lat: -7.3986, lng: 109.6972, province: 'Jawa Tengah' },
  'kabupaten banjarnegara': { lat: -7.3986, lng: 109.6972, province: 'Jawa Tengah' },
  'purbalingga': { lat: -7.3889, lng: 109.3639, province: 'Jawa Tengah' },
  'kabupaten purbalingga': { lat: -7.3889, lng: 109.3639, province: 'Jawa Tengah' },

  // --- D.I. YOGYAKARTA ---
  'yogyakarta': { lat: -7.7956, lng: 110.3695, province: 'D.I. Yogyakarta' },
  'kota yogyakarta': { lat: -7.7956, lng: 110.3695, province: 'D.I. Yogyakarta' },
  'jogja': { lat: -7.7956, lng: 110.3695, province: 'D.I. Yogyakarta' },
  'sleman': { lat: -7.7167, lng: 110.3556, province: 'D.I. Yogyakarta' },
  'kabupaten sleman': { lat: -7.7167, lng: 110.3556, province: 'D.I. Yogyakarta' },
  'bantul': { lat: -7.8878, lng: 110.3283, province: 'D.I. Yogyakarta' },
  'kabupaten bantul': { lat: -7.8878, lng: 110.3283, province: 'D.I. Yogyakarta' },
  'kulon progo': { lat: -7.8283, lng: 110.1586, province: 'D.I. Yogyakarta' },
  'kabupaten kulon progo': { lat: -7.8283, lng: 110.1586, province: 'D.I. Yogyakarta' },
  'gunungkidul': { lat: -7.9606, lng: 110.6014, province: 'D.I. Yogyakarta' },
  'kabupaten gunungkidul': { lat: -7.9606, lng: 110.6014, province: 'D.I. Yogyakarta' },

  // --- KALIMANTAN TIMUR (Balikpapan, Samarinda, IKN, dll) ---
  'balikpapan': { lat: -1.2379, lng: 116.8289, province: 'Kalimantan Timur' },
  'kota balikpapan': { lat: -1.2379, lng: 116.8289, province: 'Kalimantan Timur' },
  'samarinda': { lat: -0.5022, lng: 117.1536, province: 'Kalimantan Timur' },
  'kota samarinda': { lat: -0.5022, lng: 117.1536, province: 'Kalimantan Timur' },
  'kutai kartanegara': { lat: -0.4417, lng: 116.9806, province: 'Kalimantan Timur' },
  'kabupaten kutai kartanegara': { lat: -0.4417, lng: 116.9806, province: 'Kalimantan Timur' },
  'tenggarong': { lat: -0.4417, lng: 116.9806, province: 'Kalimantan Timur' },
  'bontang': { lat: 0.1333, lng: 117.5000, province: 'Kalimantan Timur' },
  'kota bontang': { lat: 0.1333, lng: 117.5000, province: 'Kalimantan Timur' },
  'penajam paser utara': { lat: -1.2725, lng: 116.7119, province: 'Kalimantan Timur' },
  'kabupaten penajam paser utara': { lat: -1.2725, lng: 116.7119, province: 'Kalimantan Timur' },
  'paser': { lat: -1.8667, lng: 116.0333, province: 'Kalimantan Timur' },
  'kabupaten paser': { lat: -1.8667, lng: 116.0333, province: 'Kalimantan Timur' },
  'tanah grogot': { lat: -1.8667, lng: 116.0333, province: 'Kalimantan Timur' },
  'kutai timur': { lat: 0.5414, lng: 117.5458, province: 'Kalimantan Timur' },
  'kabupaten kutai timur': { lat: 0.5414, lng: 117.5458, province: 'Kalimantan Timur' },
  'sangatta': { lat: 0.5414, lng: 117.5458, province: 'Kalimantan Timur' },
  'kutai barat': { lat: -0.2333, lng: 115.7000, province: 'Kalimantan Timur' },
  'kabupaten kutai barat': { lat: -0.2333, lng: 115.7000, province: 'Kalimantan Timur' },
  'sendawar': { lat: -0.2333, lng: 115.7000, province: 'Kalimantan Timur' },
  'berau': { lat: 2.1583, lng: 117.4889, province: 'Kalimantan Timur' },
  'kabupaten berau': { lat: 2.1583, lng: 117.4889, province: 'Kalimantan Timur' },
  'tanjung redeb': { lat: 2.1583, lng: 117.4889, province: 'Kalimantan Timur' },
  'mahakam ulu': { lat: 0.6500, lng: 115.1500, province: 'Kalimantan Timur' },
  'kabupaten mahakam ulu': { lat: 0.6500, lng: 115.1500, province: 'Kalimantan Timur' },

  // --- JAWA BARAT & BANTEN ---
  'bandung': { lat: -6.9175, lng: 107.6191, province: 'Jawa Barat' },
  'kota bandung': { lat: -6.9175, lng: 107.6191, province: 'Jawa Barat' },
  'kabupaten bandung': { lat: -7.0015, lng: 107.6288, province: 'Jawa Barat' },
  'bandung barat': { lat: -6.8439, lng: 107.4981, province: 'Jawa Barat' },
  'kabupaten bandung barat': { lat: -6.8439, lng: 107.4981, province: 'Jawa Barat' },
  'cimahi': { lat: -6.8722, lng: 107.5422, province: 'Jawa Barat' },
  'kota cimahi': { lat: -6.8722, lng: 107.5422, province: 'Jawa Barat' },
  'bogor': { lat: -6.5971, lng: 106.8060, province: 'Jawa Barat' },
  'kota bogor': { lat: -6.5971, lng: 106.8060, province: 'Jawa Barat' },
  'kabupaten bogor': { lat: -6.4833, lng: 106.8333, province: 'Jawa Barat' },
  'cibinong': { lat: -6.4833, lng: 106.8333, province: 'Jawa Barat' },
  'depok': { lat: -6.4025, lng: 106.7942, province: 'Jawa Barat' },
  'kota depok': { lat: -6.4025, lng: 106.7942, province: 'Jawa Barat' },
  'bekasi': { lat: -6.2383, lng: 106.9756, province: 'Jawa Barat' },
  'kota bekasi': { lat: -6.2383, lng: 106.9756, province: 'Jawa Barat' },
  'kabupaten bekasi': { lat: -6.3644, lng: 107.1725, province: 'Jawa Barat' },
  'cikarang': { lat: -6.3644, lng: 107.1725, province: 'Jawa Barat' },
  'sukabumi': { lat: -6.9277, lng: 106.9300, province: 'Jawa Barat' },
  'kota sukabumi': { lat: -6.9277, lng: 106.9300, province: 'Jawa Barat' },
  'kabupaten sukabumi': { lat: -6.9833, lng: 106.5500, province: 'Jawa Barat' },
  'cirebon': { lat: -6.7320, lng: 108.5523, province: 'Jawa Barat' },
  'kota cirebon': { lat: -6.7320, lng: 108.5523, province: 'Jawa Barat' },
  'kabupaten cirebon': { lat: -6.7667, lng: 108.4833, province: 'Jawa Barat' },
  'sumber': { lat: -6.7667, lng: 108.4833, province: 'Jawa Barat' },
  'tasikmalaya': { lat: -7.3274, lng: 108.2207, province: 'Jawa Barat' },
  'kota tasikmalaya': { lat: -7.3274, lng: 108.2207, province: 'Jawa Barat' },
  'kabupaten tasikmalaya': { lat: -7.3500, lng: 108.1000, province: 'Jawa Barat' },
  'karawang': { lat: -6.3056, lng: 107.3039, province: 'Jawa Barat' },
  'kabupaten karawang': { lat: -6.3056, lng: 107.3039, province: 'Jawa Barat' },
  'purwakarta': { lat: -6.5569, lng: 107.4433, province: 'Jawa Barat' },
  'kabupaten purwakarta': { lat: -6.5569, lng: 107.4433, province: 'Jawa Barat' },
  'subang': { lat: -6.5683, lng: 107.7583, province: 'Jawa Barat' },
  'kabupaten subang': { lat: -6.5683, lng: 107.7583, province: 'Jawa Barat' },
  'indramayu': { lat: -6.3264, lng: 108.3200, province: 'Jawa Barat' },
  'kabupaten indramayu': { lat: -6.3264, lng: 108.3200, province: 'Jawa Barat' },
  'garut': { lat: -7.2167, lng: 107.9000, province: 'Jawa Barat' },
  'kabupaten garut': { lat: -7.2167, lng: 107.9000, province: 'Jawa Barat' },
  'sumedang': { lat: -6.8586, lng: 107.9267, province: 'Jawa Barat' },
  'kabupaten sumedang': { lat: -6.8586, lng: 107.9267, province: 'Jawa Barat' },
  'cianjur': { lat: -6.8208, lng: 107.1394, province: 'Jawa Barat' },
  'kabupaten cianjur': { lat: -6.8208, lng: 107.1394, province: 'Jawa Barat' },
  'serang': { lat: -6.1104, lng: 106.1640, province: 'Banten' },
  'kota serang': { lat: -6.1104, lng: 106.1640, province: 'Banten' },
  'kabupaten serang': { lat: -6.1500, lng: 106.0000, province: 'Banten' },
  'tangerang': { lat: -6.1783, lng: 106.6319, province: 'Banten' },
  'kota tangerang': { lat: -6.1783, lng: 106.6319, province: 'Banten' },
  'kabupaten tangerang': { lat: -6.1986, lng: 106.4958, province: 'Banten' },
  'tigaraksa': { lat: -6.2625, lng: 106.4833, province: 'Banten' },
  'tangerang selatan': { lat: -6.2886, lng: 106.7179, province: 'Banten' },
  'kota tangerang selatan': { lat: -6.2886, lng: 106.7179, province: 'Banten' },
  'tangsel': { lat: -6.2886, lng: 106.7179, province: 'Banten' },
  'cilegon': { lat: -6.0028, lng: 106.0539, province: 'Banten' },
  'kota cilegon': { lat: -6.0028, lng: 106.0539, province: 'Banten' },
  'lebak': { lat: -6.6500, lng: 106.2167, province: 'Banten' },
  'kabupaten lebak': { lat: -6.6500, lng: 106.2167, province: 'Banten' },
  'pandeglang': { lat: -6.5333, lng: 105.8333, province: 'Banten' },
  'kabupaten pandeglang': { lat: -6.5333, lng: 105.8333, province: 'Banten' },

  // --- JAWA TIMUR ---
  'surabaya': { lat: -7.2575, lng: 112.7521, province: 'Jawa Timur' },
  'kota surabaya': { lat: -7.2575, lng: 112.7521, province: 'Jawa Timur' },
  'malang': { lat: -7.9797, lng: 112.6304, province: 'Jawa Timur' },
  'kota malang': { lat: -7.9797, lng: 112.6304, province: 'Jawa Timur' },
  'kabupaten malang': { lat: -8.1667, lng: 112.6667, province: 'Jawa Timur' },
  'kepanjen': { lat: -8.1333, lng: 112.5667, province: 'Jawa Timur' },
  'batu': { lat: -7.8700, lng: 112.5270, province: 'Jawa Timur' },
  'kota batu': { lat: -7.8700, lng: 112.5270, province: 'Jawa Timur' },
  'sidoarjo': { lat: -7.4478, lng: 112.7183, province: 'Jawa Timur' },
  'kabupaten sidoarjo': { lat: -7.4478, lng: 112.7183, province: 'Jawa Timur' },
  'gresik': { lat: -7.1566, lng: 112.6555, province: 'Jawa Timur' },
  'kabupaten gresik': { lat: -7.1566, lng: 112.6555, province: 'Jawa Timur' },
  'mojokerto': { lat: -7.4722, lng: 112.4381, province: 'Jawa Timur' },
  'kota mojokerto': { lat: -7.4722, lng: 112.4381, province: 'Jawa Timur' },
  'kabupaten mojokerto': { lat: -7.5500, lng: 112.5000, province: 'Jawa Timur' },
  'pasuruan': { lat: -7.6453, lng: 112.9075, province: 'Jawa Timur' },
  'kota pasuruan': { lat: -7.6453, lng: 112.9075, province: 'Jawa Timur' },
  'kabupaten pasuruan': { lat: -7.7167, lng: 112.8333, province: 'Jawa Timur' },
  'probolinggo': { lat: -7.7543, lng: 113.2159, province: 'Jawa Timur' },
  'kota probolinggo': { lat: -7.7543, lng: 113.2159, province: 'Jawa Timur' },
  'kabupaten probolinggo': { lat: -7.8667, lng: 113.3167, province: 'Jawa Timur' },
  'jember': { lat: -8.1724, lng: 113.7007, province: 'Jawa Timur' },
  'kabupaten jember': { lat: -8.1724, lng: 113.7007, province: 'Jawa Timur' },
  'banyuwangi': { lat: -8.2192, lng: 114.3691, province: 'Jawa Timur' },
  'kabupaten banyuwangi': { lat: -8.2192, lng: 114.3691, province: 'Jawa Timur' },
  'kediri': { lat: -7.8480, lng: 112.0178, province: 'Jawa Timur' },
  'kota kediri': { lat: -7.8480, lng: 112.0178, province: 'Jawa Timur' },
  'kabupaten kediri': { lat: -7.7500, lng: 112.1667, province: 'Jawa Timur' },
  'blitar': { lat: -8.0983, lng: 112.1681, province: 'Jawa Timur' },
  'kota blitar': { lat: -8.0983, lng: 112.1681, province: 'Jawa Timur' },
  'kabupaten blitar': { lat: -8.1333, lng: 112.2167, province: 'Jawa Timur' },
  'madiun': { lat: -7.6298, lng: 111.5239, province: 'Jawa Timur' },
  'kota madiun': { lat: -7.6298, lng: 111.5239, province: 'Jawa Timur' },
  'kabupaten madiun': { lat: -7.5500, lng: 111.6500, province: 'Jawa Timur' },
  'tuban': { lat: -6.8944, lng: 112.0478, province: 'Jawa Timur' },
  'kabupaten tuban': { lat: -6.8944, lng: 112.0478, province: 'Jawa Timur' },
  'lamongan': { lat: -7.1194, lng: 112.4142, province: 'Jawa Timur' },
  'kabupaten lamongan': { lat: -7.1194, lng: 112.4142, province: 'Jawa Timur' },
  'bojonegoro': { lat: -7.1500, lng: 111.8817, province: 'Jawa Timur' },
  'kabupaten bojonegoro': { lat: -7.1500, lng: 111.8817, province: 'Jawa Timur' },

  // --- SUMATERA & KEPULAUAN ---
  'medan': { lat: 3.5952, lng: 98.6722, province: 'Sumatera Utara' },
  'kota medan': { lat: 3.5952, lng: 98.6722, province: 'Sumatera Utara' },
  'deli serdang': { lat: 3.4167, lng: 98.6833, province: 'Sumatera Utara' },
  'kabupaten deli serdang': { lat: 3.4167, lng: 98.6833, province: 'Sumatera Utara' },
  'binjai': { lat: 3.6000, lng: 98.4833, province: 'Sumatera Utara' },
  'kota binjai': { lat: 3.6000, lng: 98.4833, province: 'Sumatera Utara' },
  'pematangsiantar': { lat: 2.9583, lng: 99.0667, province: 'Sumatera Utara' },
  'kota pematangsiantar': { lat: 2.9583, lng: 99.0667, province: 'Sumatera Utara' },
  'padang': { lat: -0.9471, lng: 100.4172, province: 'Sumatera Barat' },
  'kota padang': { lat: -0.9471, lng: 100.4172, province: 'Sumatera Barat' },
  'bukittinggi': { lat: -0.3056, lng: 100.3692, province: 'Sumatera Barat' },
  'kota bukittinggi': { lat: -0.3056, lng: 100.3692, province: 'Sumatera Barat' },
  'pekanbaru': { lat: 0.5071, lng: 101.4478, province: 'Riau' },
  'kota pekanbaru': { lat: 0.5071, lng: 101.4478, province: 'Riau' },
  'dumai': { lat: 1.6667, lng: 101.4500, province: 'Riau' },
  'kota dumai': { lat: 1.6667, lng: 101.4500, province: 'Riau' },
  'batam': { lat: 1.1301, lng: 104.0529, province: 'Kepulauan Riau' },
  'kota batam': { lat: 1.1301, lng: 104.0529, province: 'Kepulauan Riau' },
  'tanjung pinang': { lat: 0.9167, lng: 104.4500, province: 'Kepulauan Riau' },
  'kota tanjungpinang': { lat: 0.9167, lng: 104.4500, province: 'Kepulauan Riau' },
  'palembang': { lat: -2.9761, lng: 104.7754, province: 'Sumatera Selatan' },
  'kota palembang': { lat: -2.9761, lng: 104.7754, province: 'Sumatera Selatan' },
  'bandar lampung': { lat: -5.4500, lng: 105.2667, province: 'Lampung' },
  'kota bandar lampung': { lat: -5.4500, lng: 105.2667, province: 'Lampung' },

  // --- SULAWESI, BALI, NUSA TENGGARA, PAPUA ---
  'makassar': { lat: -5.1477, lng: 119.4327, province: 'Sulawesi Selatan' },
  'kota makassar': { lat: -5.1477, lng: 119.4327, province: 'Sulawesi Selatan' },
  'gowa': { lat: -5.2833, lng: 119.6333, province: 'Sulawesi Selatan' },
  'kabupaten gowa': { lat: -5.2833, lng: 119.6333, province: 'Sulawesi Selatan' },
  'maros': { lat: -5.0000, lng: 119.6500, province: 'Sulawesi Selatan' },
  'kabupaten maros': { lat: -5.0000, lng: 119.6500, province: 'Sulawesi Selatan' },
  'denpasar': { lat: -8.6705, lng: 115.2126, province: 'Bali' },
  'kota denpasar': { lat: -8.6705, lng: 115.2126, province: 'Bali' },
  'badung': { lat: -8.5833, lng: 115.1833, province: 'Bali' },
  'kabupaten badung': { lat: -8.5833, lng: 115.1833, province: 'Bali' },
  'gianyar': { lat: -8.5414, lng: 115.3267, province: 'Bali' },
  'kabupaten gianyar': { lat: -8.5414, lng: 115.3267, province: 'Bali' },
  'mataram': { lat: -8.5833, lng: 116.1167, province: 'Nusa Tenggara Barat' },
  'kota mataram': { lat: -8.5833, lng: 116.1167, province: 'Nusa Tenggara Barat' },
  'kupang': { lat: -10.1772, lng: 123.6070, province: 'Nusa Tenggara Timur' },
  'kota kupang': { lat: -10.1772, lng: 123.6070, province: 'Nusa Tenggara Timur' },
  'pontianak': { lat: -0.0263, lng: 109.3425, province: 'Kalimantan Barat' },
  'kota pontianak': { lat: -0.0263, lng: 109.3425, province: 'Kalimantan Barat' },
  'banjarmasin': { lat: -3.3194, lng: 114.5908, province: 'Kalimantan Selatan' },
  'kota banjarmasin': { lat: -3.3194, lng: 114.5908, province: 'Kalimantan Selatan' },
  'banjarbaru': { lat: -3.4400, lng: 114.8300, province: 'Kalimantan Selatan' },
  'kota banjarbaru': { lat: -3.4400, lng: 114.8300, province: 'Kalimantan Selatan' },
  'palangka raya': { lat: -2.2161, lng: 113.9139, province: 'Kalimantan Tengah' },
  'kota palangka raya': { lat: -2.2161, lng: 113.9139, province: 'Kalimantan Tengah' },
  'manado': { lat: 1.4748, lng: 124.8428, province: 'Sulawesi Utara' },
  'kota manado': { lat: 1.4748, lng: 124.8428, province: 'Sulawesi Utara' },
  'palu': { lat: -0.8917, lng: 119.8707, province: 'Sulawesi Tengah' },
  'kota palu': { lat: -0.8917, lng: 119.8707, province: 'Sulawesi Tengah' },
  'kendari': { lat: -3.9985, lng: 122.5126, province: 'Sulawesi Tenggara' },
  'kota kendari': { lat: -3.9985, lng: 122.5126, province: 'Sulawesi Tenggara' },
  'ambon': { lat: -3.6547, lng: 128.1906, province: 'Maluku' },
  'kota ambon': { lat: -3.6547, lng: 128.1906, province: 'Maluku' },
  'jayapura': { lat: -2.5337, lng: 140.7181, province: 'Papua' },
  'kota jayapura': { lat: -2.5337, lng: 140.7181, province: 'Papua' },
  'kabupaten jayapura': { lat: -2.9667, lng: 139.9500, province: 'Papua' },
  'sorong': { lat: -0.8762, lng: 131.2558, province: 'Papua Barat Daya' },
  'kota sorong': { lat: -0.8762, lng: 131.2558, province: 'Papua Barat Daya' }
};

/**
 * Normalizes text for matching administrative names.
 */
function normalizeName(str) {
  if (!str) return '';
  return str
    .toLocaleLowerCase('id-ID')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/\b(kabupaten|kota|kab\.|adm\.|administrasi)\b/g, ' ')
    .replace(/[^\p{L}\p{N}]+/gu, ' ')
    .trim();
}

/**
 * Resolves fallback coordinates for a given Indonesian city and province.
 * 
 * 1. Checks exact/normalized match in REGENCY_COORDINATES.
 * 2. Matches partial city names (e.g. "Kudus" in "Kabupaten Kudus").
 * 3. Falls back to PROVINCIAL_CAPITALS if the province is recognized.
 * 
 * @param {string} cityName - Name of the regency/city (e.g. "Kota Balikpapan", "Kabupaten Kudus")
 * @param {string} provinceName - Name of the province (e.g. "Kalimantan Timur", "Jawa Tengah")
 * @returns {{ lat: number, lng: number, label: string, source: string, precision: string } | null}
 */
export function getFallbackCityCoordinates(cityName, provinceName) {
  const normCity = normalizeName(cityName);
  const rawCityLower = (cityName || '').trim().toLowerCase();
  const normProv = normalizeName(provinceName);
  const rawProvLower = (provinceName || '').trim().toLowerCase();

  // 1. Direct key match in REGENCY_COORDINATES
  if (rawCityLower && REGENCY_COORDINATES[rawCityLower]) {
    const entry = REGENCY_COORDINATES[rawCityLower];
    return {
      lat: entry.lat,
      lng: entry.lng,
      label: `${cityName}${provinceName ? ', ' + provinceName : ''}`,
      source: 'BUILTIN_ADMINISTRATIVE_CENTROID',
      precision: 'APPROXIMATE_ADMINISTRATIVE_CENTER'
    };
  }

  // 2. Normalized key match in REGENCY_COORDINATES
  if (normCity && REGENCY_COORDINATES[normCity]) {
    const entry = REGENCY_COORDINATES[normCity];
    return {
      lat: entry.lat,
      lng: entry.lng,
      label: `${cityName}${provinceName ? ', ' + provinceName : ''}`,
      source: 'BUILTIN_ADMINISTRATIVE_CENTROID',
      precision: 'APPROXIMATE_ADMINISTRATIVE_CENTER'
    };
  }

  // 3. Substring/fuzzy match in REGENCY_COORDINATES
  if (normCity.length >= 3) {
    for (const [key, entry] of Object.entries(REGENCY_COORDINATES)) {
      const normKey = normalizeName(key);
      if (normKey === normCity || normKey.includes(normCity) || normCity.includes(normKey)) {
        // If provinceName is specified, verify province compatibility if available
        if (normProv && entry.province) {
          const entryNormProv = normalizeName(entry.province);
          if (!entryNormProv.includes(normProv) && !normProv.includes(entryNormProv)) {
            continue; // Skip cross-province false match
          }
        }
        return {
          lat: entry.lat,
          lng: entry.lng,
          label: `${cityName}${provinceName ? ', ' + provinceName : ''}`,
          source: 'BUILTIN_ADMINISTRATIVE_CENTROID',
          precision: 'APPROXIMATE_ADMINISTRATIVE_CENTER'
        };
      }
    }
  }

  // 4. Fallback to Provincial Capital / Centroid
  if (normProv) {
    for (const [provKey, provEntry] of Object.entries(PROVINCIAL_CAPITALS)) {
      const normProvKey = normalizeName(provKey);
      if (normProvKey === normProv || normProvKey.includes(normProv) || normProv.includes(normProvKey)) {
        return {
          lat: provEntry.lat,
          lng: provEntry.lng,
          label: `${cityName ? cityName + ' (Pusat ' + provEntry.name + ')' : provEntry.capital + ', ' + provEntry.name}`,
          source: 'BUILTIN_ADMINISTRATIVE_CENTROID',
          precision: 'APPROXIMATE_PROVINCIAL_CENTER'
        };
      }
    }
  }

  // 5. Fallback if cityName is actually a province name
  if (normCity) {
    for (const [provKey, provEntry] of Object.entries(PROVINCIAL_CAPITALS)) {
      const normProvKey = normalizeName(provKey);
      if (normProvKey === normCity || normProvKey.includes(normCity) || normCity.includes(normProvKey)) {
        return {
          lat: provEntry.lat,
          lng: provEntry.lng,
          label: `${provEntry.capital}, ${provEntry.name}`,
          source: 'BUILTIN_ADMINISTRATIVE_CENTROID',
          precision: 'APPROXIMATE_PROVINCIAL_CENTER'
        };
      }
    }
  }

  return null;
}
