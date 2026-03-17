import json
import sys


class Reporter:
    def print_result(self, result: dict):
        status = "✅ PASS" if result["passed"] else "❌ FAIL"
        desc = f"  {result['description']}" if result.get("description") else ""
        print(f"{status}  {result['id']}{desc}")
        for failure in result.get("failures", []):
            print(f"       {failure}")

    def print_summary(self, results: list, output_file: str = None):
        passed = sum(1 for r in results if r["passed"])
        failed = len(results) - passed

        print(f"\n{'─' * 40}")
        print(f"  {passed} passed  {failed} failed  {len(results)} total")
        print(f"{'─' * 40}")

        if output_file:
            with open(output_file, "w") as f:
                json.dump(results, f, indent=2)
            print(f"\nResults written to {output_file}")
