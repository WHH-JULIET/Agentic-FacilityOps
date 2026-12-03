
from services.security_service import SecurityService


def main():

    service = SecurityService()

    print("\n" + "=" * 55)
    print("SECURITY INTELLIGENCE SERVICE TEST")
    print("=" * 55)

    try:
        print("\n1. GENERATING SECURITY ALERTS")

        result = service.generate_alerts()

        for key, value in result.items():
            print(f"{key}: {value}")

        print("\n2. SECURITY DASHBOARD SUMMARY")

        summary = service.get_security_summary()

        for key, value in summary.items():
            print(f"{key}: {value}")

        print("\n3. ALERT RECORDS")

        alerts = service.get_alerts(limit=5)

        print(f"Retrieved alerts: {len(alerts)}")

        for alert in alerts:
            print(
                alert["alert_id"],
                "|",
                alert["event_type"],
                "|",
                alert["severity"],
                "|",
                alert["status"]
            )

        print("\n4. FACILITY-WISE SUMMARY")

        for facility_id in ["FAC-001", "FAC-002"]:

            facility_summary = service.get_security_summary(
                facility_id
            )

            print(
                facility_id,
                "| Total alerts:",
                facility_summary["total_alerts"]
            )

        print("\n5. DUPLICATE GENERATION CHECK")

        second_result = service.generate_alerts()

        print(
            "New alerts on second run:",
            second_result["alerts_created"]
        )

        print(
            "Existing alerts:",
            second_result["existing_alerts"]
        )

        print("\nSECURITY SERVICE TEST COMPLETED")

    finally:
        service.close()


if __name__ == "__main__":
    main()
