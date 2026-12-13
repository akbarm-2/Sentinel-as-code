
import argparse
import os
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "configuration" / "azure-accounts" / "accounts.yml"


def fail(message):
    print(f"[FAIL] {message}", file=sys.stderr)
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--account", help="Azure account ID to resolve")
    args = parser.parse_args()

    if not REGISTRY.exists():
        fail(f"Registry not found: {REGISTRY}")

    try:
        with REGISTRY.open("r", encoding="utf-8") as file:
            data = yaml.safe_load(file)
    except yaml.YAMLError as exc:
        fail(f"Invalid YAML: {exc}")

    if not isinstance(data, dict) or not isinstance(data.get("accounts"), list):
        fail("Registry must contain an accounts list.")

    accounts = data["accounts"]
    if not accounts:
        fail("At least one account must be configured.")

    account_ids = set()
    environments = set()

    for index, account in enumerate(accounts, start=1):
        if not isinstance(account, dict):
            fail(f"Account entry {index} must be a mapping.")

        if set(account.keys()) != {
            "account_id", "github_environment", "enabled"
        }:
            fail(f"Invalid fields in account entry {index}.")

        account_id = account["account_id"]
        environment = account["github_environment"]
        enabled = account["enabled"]

        if not isinstance(account_id, str) or not re.fullmatch(
            r"account-[a-z0-9]+", account_id
        ):
            fail(f"Invalid account_id in entry {index}: {account_id}")

        if not isinstance(environment, str):
            fail(f"Invalid GitHub Environment in entry {index}.")

        if environment != f"dev-{account_id}":
            fail(f"Environment mapping mismatch for {account_id}.")

        if type(enabled) is not bool:
            fail(f"'enabled' must be true or false for {account_id}.")

        if account_id in account_ids:
            fail(f"Duplicate account_id: {account_id}")

        if environment in environments:
            fail(f"Duplicate GitHub Environment: {environment}")

        account_ids.add(account_id)
        environments.add(environment)

    print("[PASS] Azure account registry YAML is valid.")
    print(f"[PASS] Unique accounts: {len(account_ids)}")
    print("[PASS] GitHub Environment mappings are valid.")

    if args.account:
        selected = next(
            (item for item in accounts if item["account_id"] == args.account),
            None
        )

        if selected is None:
            fail(f"Account is not registered: {args.account}")

        if selected["enabled"] is not True:
            fail(f"Account is disabled: {args.account}")

        environment = selected["github_environment"]
        print(f"[PASS] Account is enabled: {args.account}")
        print(f"[PASS] GitHub Environment: {environment}")

        output_file = os.environ.get("GITHUB_OUTPUT")
        if output_file:
            with open(output_file, "a", encoding="utf-8") as output:
                output.write(f"github_environment={environment}\n")
    else:
        print("[PASS] Enabled flags are valid.")


if __name__ == "__main__":
    main()
