
from services.occupancy_service import OccupancyService


def run_tests():

    service = OccupancyService()

    print("=" * 60)
    print("OCCUPANCY SERVICE TESTING")
    print("=" * 60)

    # 1. Facilities
    print("\n1. FACILITY LIST")
    facilities = service.get_facilities()
    print("Facilities found:", len(facilities))

    for facility in facilities:
        print(
            facility["facility_id"],
            "-",
            facility["facility_name"]
        )

    # 2. Hospital summary
    print("\n2. HOSPITAL OCCUPANCY SUMMARY")
    summary = service.get_facility_summary("FAC-001")

    if summary:
        print("Facility:", summary["facility"]["facility_name"])
        print("Total zones:", summary["total_zones"])
        print("Total capacity:", summary["total_capacity"])
        print("Total occupancy:", summary["total_occupancy"])
        print(
            "Overall utilization:",
            summary["overall_utilization_percentage"], "%"
        )
        print("Overcrowded zones:", summary["overcrowded_zones"])
    else:
        print("Hospital summary not found!")

    # 3. Zone details
    print("\n3. ZONE DETAILS")
    zone = service.get_zone_details("FAC-001", "Z-H01")

    if zone:
        print("Zone:", zone["zone"]["zone_name"])
        print("Occupancy:", zone["latest_reading"]["occupancy_count"])
        print("Capacity:", zone["latest_reading"]["capacity"])
        print(
            "Utilization:",
            zone["latest_reading"]["utilization_percentage"], "%"
        )
    else:
        print("Zone details not found!")

    # 4. Occupancy history
    print("\n4. OCCUPANCY HISTORY")
    history = service.get_occupancy_history(
        "FAC-001",
        zone_id="Z-H01",
        hours=24
    )
    print("Readings found in last 24 hours:", len(history))

    # 5. Peak occupancy
    print("\n5. PEAK OCCUPANCY")
    peaks = service.get_peak_occupancy("FAC-001")
    print("Zones analyzed:", len(peaks))

    for item in peaks[:3]:
        print(
            item["zone_name"],
            "- Peak occupancy:", item["peak_occupancy"],
            "- Peak utilization:", item["peak_utilization"], "%"
        )

    # 6. Overcrowding
    print("\n6. OVERCROWDING READINGS")
    overcrowding = service.get_overcrowding_readings(
        "FAC-001",
        limit=10
    )
    print("Overcrowding records returned:", len(overcrowding))

    print("\n" + "=" * 60)
    print("OCCUPANCY SERVICE TESTING COMPLETED")
    print("=" * 60)

    service.client.close()


if __name__ == "__main__":
    run_tests()
