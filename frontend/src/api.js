// API client for PETA-JKN Backend (FastAPI on port 8009)
const API_BASE = '/api';

export async function sendAssistantMessage(message, history = []) {
  const res = await fetch(`${API_BASE}/assistant/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, history })
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || 'Asisten belum dapat menjawab. Coba lagi nanti.');
  return data;
}

export async function fetchRegions() {
  const res = await fetch(`${API_BASE}/faskes/regions`);
  if (!res.ok) throw new Error('Gagal mengambil hierarki wilayah');
  return res.json();
}

export async function fetchServices() {
  const res = await fetch(`${API_BASE}/faskes/services`);
  if (!res.ok) throw new Error('Gagal mengambil katalog layanan klinis');
  return res.json();
}

export async function fetchFKTPList({ province, regency, q, patientLat, patientLng } = {}) {
  const params = new URLSearchParams();
  if (province) params.append('province', province);
  if (regency) params.append('regency', regency);
  if (q) params.append('q', q);
  const hasValidLat = typeof patientLat === 'number' && Number.isFinite(patientLat);
  const hasValidLng = typeof patientLng === 'number' && Number.isFinite(patientLng);
  if (hasValidLat && hasValidLng) {
    params.append('patient_lat', patientLat);
    params.append('patient_lng', patientLng);
  }

  const url = `${API_BASE}/faskes/fktp${params.toString() ? '?' + params.toString() : ''}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Gagal mengambil daftar FKTP');
  return res.json();
}

export async function fetchHospitalList({ serviceCode, province, regency, q, includeNational } = {}) {
  const params = new URLSearchParams();
  if (serviceCode) params.append('service_code', serviceCode);
  if (province) params.append('province', province);
  if (regency) params.append('regency', regency);
  if (q) params.append('q', q);
  if (includeNational !== undefined) params.append('include_national', includeNational);

  const url = `${API_BASE}/faskes/hospitals${params.toString() ? '?' + params.toString() : ''}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Gagal mengambil daftar Rumah Sakit');
  return res.json();
}

export async function fetchRecommendations(fktpCode, serviceCode, urgencyLevel = 'REGULER', options = {}) {
  const params = new URLSearchParams({
    fktp_code: fktpCode,
    service_code: serviceCode,
    urgency_level: urgencyLevel
  });
  if (options.province) params.append('province', options.province);
  if (options.regency) params.append('regency', options.regency);
  if (options.q) params.append('q', options.q);
  if (options.searchRadiusKm !== undefined && options.searchRadiusKm !== null) {
    params.append('search_radius_km', options.searchRadiusKm);
  }
  if (options.includeNational !== undefined) {
    params.append('include_national', options.includeNational);
  }
  if (options.bpjsOnly !== undefined) {
    params.append('bpjs_only', options.bpjsOnly);
  }
  if (options.simulationMode !== undefined) {
    params.append('simulation_mode', options.simulationMode);
  }
  if (options.originType) {
    params.append('origin_type', options.originType);
  }
  if (options.originName) {
    params.append('origin_name', options.originName);
  }
  if (options.originLat !== undefined && options.originLat !== null) {
    params.append('origin_lat', options.originLat);
  }
  if (options.originLng !== undefined && options.originLng !== null) {
    params.append('origin_lng', options.originLng);
  }
  if (options.referralType) {
    params.append('referral_type', options.referralType);
  }

  const res = await fetch(`${API_BASE}/faskes/recommendations?${params.toString()}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Gagal menghitung rekomendasi' }));
    throw new Error(err.detail || 'Gagal menghitung rekomendasi DWS');
  }
  return res.json();
}

export async function createReferral(payload) {
  const headers = { 'Content-Type': 'application/json' };
  if (payload && payload.idempotency_key) {
    headers['Idempotency-Key'] = payload.idempotency_key;
  }
  const res = await fetch(`${API_BASE}/referrals`, {
    method: 'POST',
    headers,
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Gagal membuat reservasi rujukan' }));
    throw new Error(err.detail || 'Gagal membuat rujukan');
  }
  return res.json();
}

export async function rejectReferral(referralCode, payload) {
  const res = await fetch(`${API_BASE}/referrals/${referralCode}/reject`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Gagal menolak rujukan' }));
    throw new Error(err.detail || 'Gagal menolak rujukan');
  }
  return res.json();
}

export async function approveReferral(referralCode, payload = {}) {
  const res = await fetch(`${API_BASE}/referrals/${referralCode}/approve`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Gagal mengesahkan rujukan' }));
    throw new Error(err.detail || 'Gagal mengesahkan rujukan');
  }
  return res.json();
}

export async function fetchReferralByCode(referralCode) {
  const res = await fetch(`${API_BASE}/referrals/${referralCode}`);
  if (!res.ok) throw new Error('Rujukan tidak ditemukan');
  return res.json();
}

export async function fetchTicket(ticketCode) {
  const res = await fetch(`${API_BASE}/tickets/${ticketCode}`);
  if (!res.ok) throw new Error('Tiket rujukan tidak ditemukan');
  return res.json();
}

export async function checkinTicket(token, hospitalCode, officerId = 'PETUGAS-ADM-01') {
  const res = await fetch(`${API_BASE}/tickets/checkin`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      token: token,
      hospital_code: hospitalCode,
      officer_id: officerId
    })
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Validasi check-in gagal' }));
    throw new Error(err.detail || 'Validasi check-in gagal');
  }
  return res.json();
}

export async function updateCapacity(payload) {
  const res = await fetch(`${API_BASE}/faskes/capacity`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Gagal update kapasitas' }));
    throw new Error(err.detail || 'Gagal update kapasitas');
  }
  return res.json();
}

export async function fetchAuditLogs() {
  const res = await fetch(`${API_BASE}/audit/logs`);
  if (!res.ok) throw new Error('Gagal mengambil audit log');
  return res.json();
}

export async function fetchSystemStatus() {
  const res = await fetch(`${API_BASE}/audit/status`);
  if (!res.ok) throw new Error('Gagal mengambil status sistem');
  return res.json();
}

export async function fetchHealthCheck() {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error('Gagal mengambil status kesehatan sistem');
  return res.json();
}

export async function fetchDirectoryFacilities({
  q,
  province,
  regencyCity,
  hospitalClass,
  facilityType,
  bpjsOnly,
  coordinateStatus,
  hasCoords,
  minLng,
  minLat,
  maxLng,
  maxLat,
  page = 1,
  limit = 20
} = {}) {
  const params = new URLSearchParams();
  if (q) params.append('q', q);
  if (province) params.append('province', province);
  if (regencyCity) params.append('regency_city', regencyCity);
  if (hospitalClass) params.append('hospital_class', hospitalClass);
  if (facilityType) params.append('facility_type', facilityType);
  if (bpjsOnly) params.append('bpjs_only', 'true');
  if (coordinateStatus) params.append('coordinate_status', coordinateStatus);
  if (hasCoords) params.append('has_coords', 'true');
  if (minLng !== undefined && minLat !== undefined && maxLng !== undefined && maxLat !== undefined) {
    params.append('min_lng', minLng);
    params.append('min_lat', minLat);
    params.append('max_lng', maxLng);
    params.append('max_lat', maxLat);
  }
  params.append('page', page);
  params.append('limit', limit);

  const res = await fetch(`${API_BASE}/directory/facilities?${params.toString()}`);
  if (!res.ok) throw new Error('Gagal mengambil direktori fasilitas kesehatan');
  return res.json();
}

export async function fetchFacilityDetail(facilityId) {
  const res = await fetch(`${API_BASE}/directory/facilities/${encodeURIComponent(facilityId)}`);
  if (!res.ok) throw new Error('Fasilitas kesehatan tidak ditemukan');
  return res.json();
}

export async function fetchDirectoryProvinces() {
  const res = await fetch(`${API_BASE}/directory/provinces`);
  if (!res.ok) throw new Error('Gagal mengambil daftar provinsi');
  return res.json();
}

export async function fetchDirectoryStatistics() {
  const res = await fetch(`${API_BASE}/directory/statistics`);
  if (!res.ok) throw new Error('Gagal mengambil statistik direktori');
  return res.json();
}

export async function fetchDirectoryRegencies({ province } = {}) {
  const params = new URLSearchParams();
  if (province) params.append('province', province);
  const url = `${API_BASE}/directory/regencies${params.toString() ? '?' + params.toString() : ''}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Gagal mengambil daftar kabupaten/kota direktori');
  return res.json();
}

export async function fetchSiranapStatus() {
  const res = await fetch(`${API_BASE}/siranap/status`);
  if (!res.ok) throw new Error('Gagal mengambil status integrasi SIRANAP');
  return res.json();
}

export async function fetchSiranapHospitals({ regencyCode = '3319' } = {}) {
  const res = await fetch(`${API_BASE}/siranap/hospitals?regency_code=${encodeURIComponent(regencyCode)}`);
  if (!res.ok) throw new Error('Gagal mengambil ketersediaan tempat tidur SIRANAP');
  return res.json();
}

export async function fetchSiranapSimulationCatalog({ page = 1, pageSize = 25, q = '', province = '', regencyCity = '' } = {}) {
  const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
  if (q) params.set('q', q);
  if (province) params.set('province', province);
  if (regencyCity) params.set('regency_city', regencyCity);
  const res = await fetch(`${API_BASE}/siranap/simulation-catalog?${params}`);
  if (!res.ok) throw new Error('Gagal mengambil katalog simulasi kapasitas rumah sakit');
  return res.json();
}

export async function fetchSiranapHospitalDetail(hospitalIdentifier) {
  const res = await fetch(`${API_BASE}/siranap/hospitals/${encodeURIComponent(hospitalIdentifier)}`);
  if (!res.ok) throw new Error('Data SIRANAP rumah sakit tidak ditemukan');
  return res.json();
}

export async function fetchRiskDashboard({ staleThresholdMinutes } = {}) {
  const params = new URLSearchParams();
  if (staleThresholdMinutes !== undefined) {
    params.append('stale_threshold_minutes', staleThresholdMinutes);
  }
  // cache_bust ensures verifiers always see fresh data
  params.append('cache_bust', Date.now());
  const res = await fetch(`${API_BASE}/risk/dashboard?${params.toString()}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Gagal memuat dashboard sinyal risiko' }));
    throw new Error(err.detail || 'Gagal memuat dashboard sinyal risiko');
  }
  return res.json();
}

export async function fetchRiskFktpDetail(fktpCode) {
  const res = await fetch(`${API_BASE}/risk/fktp/${encodeURIComponent(fktpCode)}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Detail FKTP tidak ditemukan' }));
    throw new Error(err.detail || 'Detail FKTP tidak ditemukan');
  }
  return res.json();
}

export async function fetchA1Signals({ fktpCode, limit = 100 } = {}) {
  const params = new URLSearchParams({ limit: String(limit) });
  if (fktpCode) params.append('fktp_code', fktpCode);
  const res = await fetch(`${API_BASE}/risk/a1-signals?${params}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Gagal memuat sinyal A1' }));
    throw new Error(err.detail || 'Gagal memuat sinyal A1');
  }
  return res.json();
}

export async function fetchA1Summary() {
  const res = await fetch(`${API_BASE}/risk/dashboard/a1-summary`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Gagal memuat ringkasan A1' }));
    throw new Error(err.detail || 'Gagal memuat ringkasan A1');
  }
  return res.json();
}

export async function summarizeSignal(signal) {
  const res = await fetch(`${API_BASE}/risk/summarize`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ signal }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Gagal menghasilkan ringkasan AI' }));
    throw new Error(err.detail || 'Gagal menghasilkan ringkasan AI');
  }
  return res.json();
}

export async function fetchReferralReasonCodes() {
  const res = await fetch(`${API_BASE}/referrals/meta/alasan-kode`);
  if (!res.ok) throw new Error('Gagal mengambil kode alasan rujukan');
  return res.json(); // { kode_alasan_options: [{value, label, description}] }
}

export async function explainRank(payload) {
  // payload matches ExplainRankRequest schema
  const res = await fetch(`${API_BASE}/referrals/explain-rank`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Gagal menghasilkan penjelasan AI' }));
    throw new Error(err.detail || 'Gagal menghasilkan penjelasan AI');
  }
  return res.json();
}

export async function nlpDashboardQuery(query) {
  const res = await fetch(`${API_BASE}/risk/dashboard/nlp-query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Gagal memproses kueri' }));
    throw new Error(err.detail || 'Gagal memproses kueri pencarian');
  }
  return res.json();
}

export async function fetchFrictionLogs({ minOverrideCount = 1 } = {}) {
  const params = new URLSearchParams({ min_override_count: String(minOverrideCount) });
  const res = await fetch(`${API_BASE}/risk/dashboard/friction-logs?${params}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Gagal memuat data friction log' }));
    throw new Error(err.detail || 'Gagal memuat data friction log audit');
  }
  return res.json();
}

export async function getReferralFhir(referralCode) {
  const res = await fetch(`${API_BASE}/referrals/${encodeURIComponent(referralCode)}/fhir`, {
    headers: { 'Accept': 'application/fhir+json' },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'FHIR resource tidak ditemukan' }));
    throw new Error(err.detail || 'Gagal mengambil FHIR resource');
  }
  return res.json();
}
