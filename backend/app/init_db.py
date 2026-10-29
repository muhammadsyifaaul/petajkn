"""
Database initialization and verification module for PETA-JKN.
Ensures indexes, initial FKTP & Hospital records (if empty), and national facility directory
are set up idempotently without dropping or modifying existing operational data.
"""

import os
import sys
import asyncio
from datetime import datetime, timezone
from pymongo import MongoClient, GEOSPHERE, ASCENDING
from app.config import settings
from app.database import connect_to_mongo, close_mongo_connection
from app.importers.facility_importer import import_facilities_from_file


def init_database_sync():
    """Synchronous database initialization for container startup."""
    print(f"Connecting to MongoDB at {settings.MONGODB_URI}...")
    client = MongoClient(settings.MONGODB_URI)
    db = client[settings.MONGODB_DB_NAME]
    print(f"Target Database: {db.name}")

    # 1. Ensure indexes
    print("Ensuring database indexes...")
    def safe_create_index(col, keys, **kwargs):
        try:
            col.create_index(keys, **kwargs)
        except Exception as e:
            print(f"Notice on {col.name} index {keys}: {e}")

    safe_create_index(db.fktps, [("location", GEOSPHERE)])
    safe_create_index(db.fktps, [("code", ASCENDING)], unique=True)
    safe_create_index(db.hospitals, [("location", GEOSPHERE)])
    safe_create_index(db.hospitals, [("code", ASCENDING)], unique=True)
    
    safe_create_index(db.facility_directory, [("facility_id", ASCENDING)], unique=True)
    safe_create_index(db.facility_directory, [("coordinates", GEOSPHERE)])
    safe_create_index(db.facility_directory, [("province", ASCENDING)])
    safe_create_index(db.facility_directory, [("hospital_class", ASCENDING)])
    safe_create_index(db.facility_directory, [("bpjs_contract_status", ASCENDING)])

    safe_create_index(db.referrals, [("referral_id", ASCENDING)], unique=True, sparse=True)
    safe_create_index(db.referrals, [("ticket_token_hash", ASCENDING)], sparse=True)
    safe_create_index(db.tickets, [("ticket_code", ASCENDING)], unique=True, sparse=True)
    safe_create_index(db.tickets, [("token_hash", ASCENDING)], unique=True)
    safe_create_index(db.tickets, [("status", ASCENDING)])
    safe_create_index(db.audit_logs, [("created_at", ASCENDING)])
    safe_create_index(db.audit_logs, [("timestamp", ASCENDING)])

    now = datetime.now(timezone.utc)

    # 2. Seed / Sync FKTPs for Kudus pilot area
    print("Ensuring FKTPs for Kudus pilot area...")
    fktps_data = [
        {
            "code": "FKTP-KDS-01",
            "name": "Puskesmas Wergu Wetan",
            "type": "Puskesmas",
            "address": "Jl. Cendrawasih No. 12, Wergu Wetan",
            "city": "Kudus",
            "province": "Jawa Tengah",
            "regency_city": "Kabupaten Kudus",
            "district": "Kota Kudus",
            "location": {"type": "Point", "coordinates": [110.8402, -6.8048]},
            "created_at": now
        },
        {
            "code": "FKTP-KDS-02",
            "name": "Puskesmas Jati",
            "type": "Puskesmas",
            "address": "Jl. Agil Kusumadya No. 45, Jati",
            "city": "Kudus",
            "province": "Jawa Tengah",
            "regency_city": "Kabupaten Kudus",
            "district": "Jati",
            "location": {"type": "Point", "coordinates": [110.8315, -6.8210]},
            "created_at": now
        },
        {
            "code": "FKTP-KDS-03",
            "name": "Klinik Pratama Sehat Mandiri",
            "type": "Klinik Pratama",
            "address": "Jl. Jenderal Sudirman No. 88, Kramat",
            "city": "Kudus",
            "province": "Jawa Tengah",
            "regency_city": "Kabupaten Kudus",
            "district": "Kota Kudus",
            "location": {"type": "Point", "coordinates": [110.8520, -6.8120]},
            "created_at": now
        }
    ]
    for fktp in fktps_data:
        db.fktps.update_one(
            {"code": fktp["code"]},
            {
                "$set": {"name": fktp["name"]},
                "$setOnInsert": {k: v for k, v in fktp.items() if k != "name"}
            },
            upsert=True
        )
    print("FKTP initialization complete.")

    # 3. Seed / Sync Hospitals for Kudus pilot area
    print("Ensuring Hospitals & sanitizing names/sources for Kudus pilot area...")
    hospitals_data = [
        {
            "code": "RS-KDS-01",
            "name": "RSUD dr. Loekmono Hadi",
            "type": "Rumah Sakit Tipe B",
            "address": "Jl. dr. Lukmonohadi No. 19, Kudus",
            "city": "Kudus",
            "province": "Jawa Tengah",
            "regency_city": "Kabupaten Kudus",
            "district": "Kota Kudus",
            "location": {"type": "Point", "coordinates": [110.8351, -6.8087]},
            "total_beds": 350,
            "occupied_beds": 315,
            "bor": 90.0,
            "services": [
                {"code": "POLI_JANTUNG", "name": "Spesialis Jantung & Pembuluh Darah", "doctor_name": "dr. H. Prasetyo, Sp.JP(K)", "quota_total": 25, "quota_remaining": 2, "schedule": "08:00 - 13:00"},
                {"code": "POLI_PENYAKIT_DALAM", "name": "Spesialis Penyakit Dalam", "doctor_name": "dr. Siti Aminah, Sp.PD", "quota_total": 30, "quota_remaining": 4, "schedule": "08:30 - 14:00"},
                {"code": "POLI_MATA", "name": "Spesialis Mata", "doctor_name": "dr. Budi Santoso, Sp.M", "quota_total": 20, "quota_remaining": 3, "schedule": "09:00 - 13:30"},
                {"code": "POLI_BEDAH", "name": "Spesialis Bedah Umum", "doctor_name": "dr. Hendra Wijaya, Sp.B", "quota_total": 20, "quota_remaining": 1, "schedule": "08:00 - 12:00"}
            ],
            "updated_at": now,
            "data_source": "Data Simulasi PETA-JKN"
        },
        {
            "code": "RS-KDS-02",
            "name": "RSU 'Aisyiyah Kudus",
            "type": "Rumah Sakit Tipe C",
            "address": "Jl. H.M. Subchan ZE No. 54, Kudus",
            "city": "Kudus",
            "province": "Jawa Tengah",
            "regency_city": "Kabupaten Kudus",
            "district": "Kota Kudus",
            "location": {"type": "Point", "coordinates": [110.8475, -6.8142]},
            "total_beds": 160,
            "occupied_beds": 72,
            "bor": 45.0,
            "services": [
                {"code": "POLI_JANTUNG", "name": "Spesialis Jantung & Pembuluh Darah", "doctor_name": "dr. Rizki Pratama, Sp.JP", "quota_total": 25, "quota_remaining": 18, "schedule": "08:00 - 14:00"},
                {"code": "POLI_PENYAKIT_DALAM", "name": "Spesialis Penyakit Dalam", "doctor_name": "dr. Dewi Kusuma, Sp.PD", "quota_total": 30, "quota_remaining": 22, "schedule": "08:00 - 14:00"},
                {"code": "POLI_MATA", "name": "Spesialis Mata", "doctor_name": "dr. Farhan, Sp.M", "quota_total": 20, "quota_remaining": 14, "schedule": "08:30 - 13:00"},
                {"code": "POLI_BEDAH", "name": "Spesialis Bedah Umum", "doctor_name": "dr. Agung Nugroho, Sp.B", "quota_total": 20, "quota_remaining": 15, "schedule": "09:00 - 14:00"}
            ],
            "updated_at": now,
            "data_source": "Data Simulasi PETA-JKN"
        },
        {
            "code": "RS-KDS-03",
            "name": "RS Mardi Rahayu",
            "type": "Rumah Sakit Tipe B",
            "address": "Jl. AKBP Agil Kusumadya No. 110, Kudus",
            "city": "Kudus",
            "province": "Jawa Tengah",
            "regency_city": "Kabupaten Kudus",
            "district": "Jati",
            "location": {"type": "Point", "coordinates": [110.8329, -6.8285]},
            "total_beds": 280,
            "occupied_beds": 196,
            "bor": 70.0,
            "services": [
                {"code": "POLI_JANTUNG", "name": "Spesialis Jantung & Pembuluh Darah", "doctor_name": "dr. Andreas, Sp.JP", "quota_total": 20, "quota_remaining": 6, "schedule": "08:00 - 13:00"},
                {"code": "POLI_PENYAKIT_DALAM", "name": "Spesialis Penyakit Dalam", "doctor_name": "dr. Maria, Sp.PD", "quota_total": 25, "quota_remaining": 7, "schedule": "08:00 - 13:30"},
                {"code": "POLI_BEDAH", "name": "Spesialis Bedah Umum", "doctor_name": "dr. Samuel, Sp.B", "quota_total": 15, "quota_remaining": 4, "schedule": "08:30 - 12:30"}
            ],
            "updated_at": now,
            "data_source": "Data Simulasi PETA-JKN"
        },
        {
            "code": "RS-KDS-04",
            "name": "RS Kumala Siwi Mijen",
            "type": "Rumah Sakit Tipe D",
            "address": "Jl. Kudus-Jepara KM 6, Mijen, Kaliwungu",
            "city": "Kudus",
            "province": "Jawa Tengah",
            "regency_city": "Kabupaten Kudus",
            "district": "Kaliwungu",
            "location": {"type": "Point", "coordinates": [110.7985, -6.7921]},
            "total_beds": 80,
            "occupied_beds": 36,
            "bor": 45.0,
            "services": [
                {"code": "POLI_PENYAKIT_DALAM", "name": "Spesialis Penyakit Dalam", "doctor_name": "dr. Wahyu, Sp.PD", "quota_total": 20, "quota_remaining": 12, "schedule": "09:00 - 13:00"},
                {"code": "POLI_BEDAH", "name": "Spesialis Bedah Umum", "doctor_name": "dr. Anton, Sp.B", "quota_total": 10, "quota_remaining": 6, "schedule": "08:00 - 11:30"}
            ],
            "updated_at": now,
            "data_source": "Data Simulasi PETA-JKN"
        }
    ]
    for hosp in hospitals_data:
        db.hospitals.update_one(
            {"code": hosp["code"]},
            {
                "$set": {
                    "name": hosp["name"],
                    "data_source": hosp["data_source"]
                },
                "$setOnInsert": {k: v for k, v in hosp.items() if k not in ["name", "data_source"]}
            },
            upsert=True
        )
    print("Hospital initialization & name/source synchronization complete.")

    client.close()

    # 4. Import national directory
    sample_path = os.path.join(os.path.dirname(__file__), "..", "data", "national_facilities_sample.json")
    if os.path.exists(sample_path):
        print(f"Importing national facilities from {sample_path}...")
        async def _import_nat():
            await connect_to_mongo()
            try:
                rep = await import_facilities_from_file(sample_path, dry_run=False)
                return rep.to_dict()
            finally:
                await close_mongo_connection()

        summary = asyncio.run(_import_nat())
        print(f"National facilities import complete: {summary}")
    else:
        print(f"Notice: Sample data not found at {sample_path}, skipping national directory import.")


if __name__ == "__main__":
    init_database_sync()
