import sys
import os
from datetime import datetime, timezone
from pymongo import MongoClient, GEOSPHERE, ASCENDING

# Direct connection to local MongoDB database dedicated to PETA-JKN
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017")
DB_NAME = "peta_jkn_db"

def seed_database():
    print(f"Connecting to MongoDB at {MONGODB_URI}...")
    client = MongoClient(MONGODB_URI)
    
    # Strictly ensure we only touch peta_jkn_db
    db = client[DB_NAME]
    print(f"Target Database: {db.name} (Isolated from other local databases)")

    # 1. Reset collections inside peta_jkn_db ONLY
    db.fktps.drop()
    db.hospitals.drop()
    db.referrals.drop()
    db.tickets.drop()
    db.audit_logs.drop()
    print("Cleared existing collections in peta_jkn_db.")

    now = datetime.now(timezone.utc)

    # 2. Seed FKTPs (Fasilitas Kesehatan Tingkat Pertama)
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
            "location": {
                "type": "Point",
                "coordinates": [110.8402, -6.8048]  # [lng, lat]
            }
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
            "location": {
                "type": "Point",
                "coordinates": [110.8315, -6.8210]
            }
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
            "location": {
                "type": "Point",
                "coordinates": [110.8520, -6.8120]
            }
        }
    ]
    db.fktps.insert_many(fktps_data)
    db.fktps.create_index([("code", ASCENDING)], unique=True)
    print(f"Seeded {len(fktps_data)} FKTP records.")

    # 3. Seed Hospitals (FKRTL) with realistic capacity simulation
    # RSUD: Simulates "RS Favorit Syndrome" (>85% BOR)
    # Aisyiyah: Simulates "Optimal Alternative" (<50% BOR)
    # Mardirahayu: Moderate BOR (70%)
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
            "location": {
                "type": "Point",
                "coordinates": [110.8351, -6.8087]
            },
            "total_beds": 350,
            "occupied_beds": 315,
            "bor": 90.0,  # CRITICAL OVERCAPACITY (>85%)
            "services": [
                {
                    "code": "POLI_JANTUNG",
                    "name": "Spesialis Jantung & Pembuluh Darah",
                    "doctor_name": "dr. H. Prasetyo, Sp.JP(K)",
                    "quota_total": 25,
                    "quota_remaining": 2,  # Hampir habis
                    "schedule": "08:00 - 13:00"
                },
                {
                    "code": "POLI_PENYAKIT_DALAM",
                    "name": "Spesialis Penyakit Dalam",
                    "doctor_name": "dr. Siti Aminah, Sp.PD",
                    "quota_total": 30,
                    "quota_remaining": 4,
                    "schedule": "08:30 - 14:00"
                },
                {
                    "code": "POLI_MATA",
                    "name": "Spesialis Mata",
                    "doctor_name": "dr. Budi Santoso, Sp.M",
                    "quota_total": 20,
                    "quota_remaining": 3,
                    "schedule": "09:00 - 13:30"
                },
                {
                    "code": "POLI_BEDAH",
                    "name": "Spesialis Bedah Umum",
                    "doctor_name": "dr. Hendra Wijaya, Sp.B",
                    "quota_total": 20,
                    "quota_remaining": 1,
                    "schedule": "08:00 - 12:00"
                }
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
            "location": {
                "type": "Point",
                "coordinates": [110.8475, -6.8142]
            },
            "total_beds": 160,
            "occupied_beds": 72,
            "bor": 45.0,  # HEALTHY & OPTIMAL (<50%)
            "services": [
                {
                    "code": "POLI_JANTUNG",
                    "name": "Spesialis Jantung & Pembuluh Darah",
                    "doctor_name": "dr. Rizki Pratama, Sp.JP",
                    "quota_total": 25,
                    "quota_remaining": 18,  # Kuota sangat longgar
                    "schedule": "08:00 - 14:00"
                },
                {
                    "code": "POLI_PENYAKIT_DALAM",
                    "name": "Spesialis Penyakit Dalam",
                    "doctor_name": "dr. Dewi Kusuma, Sp.PD",
                    "quota_total": 30,
                    "quota_remaining": 22,
                    "schedule": "08:00 - 14:00"
                },
                {
                    "code": "POLI_MATA",
                    "name": "Spesialis Mata",
                    "doctor_name": "dr. Farhan, Sp.M",
                    "quota_total": 20,
                    "quota_remaining": 14,
                    "schedule": "08:30 - 13:00"
                },
                {
                    "code": "POLI_BEDAH",
                    "name": "Spesialis Bedah Umum",
                    "doctor_name": "dr. Agung Nugroho, Sp.B",
                    "quota_total": 20,
                    "quota_remaining": 15,
                    "schedule": "08:00 - 13:00"
                }
            ],
            "updated_at": now,
            "data_source": "Data Simulasi PETA-JKN"
        },
        {
            "code": "RS-KDS-03",
            "name": "RS Mardi Rahayu",
            "type": "Rumah Sakit Tipe B",
            "address": "Jl. AKBP R. Agil Kusumadya No. 110, Kudus",
            "city": "Kudus",
            "province": "Jawa Tengah",
            "regency_city": "Kabupaten Kudus",
            "district": "Jati",
            "location": {
                "type": "Point",
                "coordinates": [110.8250, -6.8280]
            },
            "total_beds": 280,
            "occupied_beds": 196,
            "bor": 70.0,  # MODERATE (70%)
            "services": [
                {
                    "code": "POLI_JANTUNG",
                    "name": "Spesialis Jantung & Pembuluh Darah",
                    "doctor_name": "dr. Andreas Wibowo, Sp.JP",
                    "quota_total": 20,
                    "quota_remaining": 8,
                    "schedule": "08:00 - 13:00"
                },
                {
                    "code": "POLI_PENYAKIT_DALAM",
                    "name": "Spesialis Penyakit Dalam",
                    "doctor_name": "dr. Melissa Putri, Sp.PD",
                    "quota_total": 25,
                    "quota_remaining": 9,
                    "schedule": "08:30 - 14:00"
                },
                {
                    "code": "POLI_MATA",
                    "name": "Spesialis Mata",
                    "doctor_name": "dr. Antonius, Sp.M",
                    "quota_total": 20,
                    "quota_remaining": 7,
                    "schedule": "09:00 - 13:00"
                },
                {
                    "code": "POLI_BEDAH",
                    "name": "Spesialis Bedah Umum",
                    "doctor_name": "dr. Markus S., Sp.B",
                    "quota_total": 20,
                    "quota_remaining": 6,
                    "schedule": "08:00 - 12:30"
                }
            ],
            "updated_at": now,
            "data_source": "Data Simulasi PETA-JKN"
        },
        {
            "code": "RS-KDS-04",
            "name": "RS Kumala Siwi Mijen",
            "type": "Rumah Sakit Tipe D",
            "address": "Jl. Jepara - Kudus KM 8, Mijen",
            "city": "Kudus",
            "province": "Jawa Tengah",
            "regency_city": "Kabupaten Kudus",
            "district": "Kaliwungu",
            "location": {
                "type": "Point",
                "coordinates": [110.7920, -6.8390]
            },
            "total_beds": 90,
            "occupied_beds": 35,
            "bor": 38.9,  # HEALTHY & UNDERUTILIZED (<40%)
            "services": [
                {
                    "code": "POLI_PENYAKIT_DALAM",
                    "name": "Spesialis Penyakit Dalam",
                    "doctor_name": "dr. Indah Permata, Sp.PD",
                    "quota_total": 25,
                    "quota_remaining": 19,
                    "schedule": "08:00 - 13:00"
                },
                {
                    "code": "POLI_BEDAH",
                    "name": "Spesialis Bedah Umum",
                    "doctor_name": "dr. Doni Kusuma, Sp.B",
                    "quota_total": 15,
                    "quota_remaining": 11,
                    "schedule": "08:30 - 13:00"
                }
            ],
            "updated_at": now,
            "data_source": "Data Simulasi PETA-JKN"
        }
    ]
    db.hospitals.insert_many(hospitals_data)
    db.hospitals.create_index([("location", GEOSPHERE)])
    db.hospitals.create_index([("code", ASCENDING)], unique=True)
    print(f"Seeded {len(hospitals_data)} Hospital records with 2dsphere geospasial index.")

    # 4. Insert Initial Audit Log
    db.audit_logs.insert_one({
        "action": "SYSTEM_DATABASE_INITIALIZED",
        "actor_role": "SYSTEM",
        "details": {"database": DB_NAME, "environment": "development"},
        "created_at": now
    })
    print("Database seeding completed successfully.")

if __name__ == "__main__":
    seed_database()
