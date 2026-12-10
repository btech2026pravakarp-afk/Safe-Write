"""SafeWrite: order processing with backup and recovery.

This project demonstrates how to protect a text file while adding a batch
of customer orders. It uses only Python's standard library.
"""

import csv
import math
import shutil
from pathlib import Path


# All project files are found beside this Python file, so the program can be
# started from any working directory.
PROJECT_FOLDER = Path(__file__).resolve().parent
ORDERS_FILE = PROJECT_FOLDER / "orders.txt"
BACKUP_FILE = PROJECT_FOLDER / "orders.bak"
ORIGINAL_FILE = PROJECT_FOLDER / "orders_original.txt"
NEW_ORDERS_FILE = PROJECT_FOLDER / "new_orders.txt"

COLUMNS = ["order_id", "customer", "amount"]


def load_orders(file_path):
    """Read orders from a comma-separated text file and return a list of rows."""
    file_path = Path(file_path)

    with file_path.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames is None:
            raise ValueError(f"{file_path.name} is empty or has no header.")

        missing_columns = [column for column in COLUMNS if column not in reader.fieldnames]
        if missing_columns:
            raise ValueError(
                f"{file_path.name} must contain these columns: "
                f"{', '.join(COLUMNS)}. Missing: {', '.join(missing_columns)}"
            )

        rows = []
        for row in reader:
            # Ignore completely blank lines in the input file.
            if not any(value and value.strip() for value in row.values() if value is not None):
                continue
            rows.append({column: (row.get(column) or "").strip() for column in COLUMNS})

    return rows


def validate_order(raw_order):
    """Check one order and return a clean row ready to be saved."""
    order_id = str(raw_order.get("order_id", "")).strip()
    customer = str(raw_order.get("customer", "")).strip()
    amount_text = str(raw_order.get("amount", "")).strip()

    if not order_id:
        raise ValueError("Order ID cannot be empty.")
    if not customer:
        raise ValueError(f"Customer name is missing for order {order_id}.")

    try:
        amount = float(amount_text)
    except (TypeError, ValueError):
        raise ValueError(f"Amount for order {order_id} must be a number.")

    if not math.isfinite(amount):
        raise ValueError(f"Amount for order {order_id} must be a finite number.")
    if amount < 0:
        raise ValueError(f"Amount for order {order_id} cannot be negative.")

    # Store amounts consistently with two decimal places. Zero is allowed.
    return {
        "order_id": order_id,
        "customer": customer,
        "amount": f"{amount:.2f}",
    }


def process_batch(batch_file, orders_file=ORDERS_FILE, backup_file=BACKUP_FILE):
    """Back up orders, write a batch, and restore the backup if anything fails.

    The first invalid order stops the batch. Any new orders written earlier in
    that same batch are rolled back when the backup is restored.
    """
    batch_file = Path(batch_file)
    orders_file = Path(orders_file)
    backup_file = Path(backup_file)

    result = {
        "success": False,
        "message": "",
        "added_ids": [],
        "rolled_back_ids": [],
        "rejected_order": None,
        "not_processed_ids": [],
        "backup_created": False,
        "backup_restored": False,
    }

    output_file = None
    batch_orders = []

    try:
        # Read the batch before changing the main orders file.
        batch_orders = load_orders(batch_file)
        if not batch_orders:
            raise ValueError("The selected batch has no orders to process.")
        if not orders_file.is_file():
            raise FileNotFoundError(f"Could not find {orders_file.name}.")

        # IMPORTANT: create the backup before opening orders.txt for writing.
        shutil.copy2(orders_file, backup_file)
        result["backup_created"] = True

        # Read the original data from the backup, not from the file being changed.
        old_orders = load_orders(backup_file)
        known_ids = {row["order_id"] for row in old_orders}

        # Open the main file for writing only after the backup is safe.
        output_file = orders_file.open("w", newline="", encoding="utf-8")
        writer = csv.writer(output_file)
        writer.writerow(COLUMNS)

        # Keep every existing order, then add the new batch one order at a time.
        for old_order in old_orders:
            writer.writerow([old_order[column] for column in COLUMNS])

        for index, raw_order in enumerate(batch_orders):
            try:
                order = validate_order(raw_order)
                if order["order_id"] in known_ids:
                    raise ValueError(f"Order ID {order['order_id']} already exists.")
            except ValueError as validation_error:
                rejected_id = str(raw_order.get("order_id", "")).strip() or "(missing ID)"
                result["rejected_order"] = {
                    "order_id": rejected_id,
                    "reason": str(validation_error),
                }
                result["not_processed_ids"] = [
                    str(item.get("order_id", "")).strip() or "(missing ID)"
                    for item in batch_orders[index + 1 :]
                ]
                raise

            writer.writerow([order[column] for column in COLUMNS])
            result["added_ids"].append(order["order_id"])
            known_ids.add(order["order_id"])

        # Close explicitly so a disk-write error is caught before success is reported.
        output_file.close()
        result["success"] = True
        result["message"] = "All orders in the batch were saved successfully."

    except Exception as error:
        result["message"] = str(error)

        # Close the partially written file before restoring the backup.
        if output_file is not None and not output_file.closed:
            try:
                output_file.close()
            except OSError:
                pass

        # Restore the original file whenever a backup was successfully created.
        if result["backup_created"]:
            try:
                shutil.copy2(backup_file, orders_file)
                result["backup_restored"] = True
                result["rolled_back_ids"] = list(result["added_ids"])
            except OSError as restore_error:
                result["message"] += f" Backup restoration also failed: {restore_error}"

    finally:
        # FINALLY runs after both success and failure, so no file handle is left open.
        if output_file is not None and not output_file.closed:
            try:
                output_file.close()
            except OSError:
                pass

    return result


def show_result(result):
    """Print a clear summary for the person running the project."""
    print("\n========== ORDER UPDATE RESULT ==========")

    if result["success"]:
        print("STATUS: SUCCESS")
        print(result["message"])
        print("Orders added:", ", ".join(result["added_ids"]))
        print("The original file is also available as orders.bak.")
    else:
        print("STATUS: FAILED - BACKUP AND RECOVERY CHECK")
        print("Reason:", result["message"])

        rejected = result["rejected_order"]
        if rejected:
            print(f"Rejected order: {rejected['order_id']}")
            print("Rejection reason:", rejected["reason"])

        if result["rolled_back_ids"]:
            print(
                "Earlier orders from this batch were rolled back:",
                ", ".join(result["rolled_back_ids"]),
            )

        if result["not_processed_ids"]:
            print(
                "Orders not reached after the error:",
                ", ".join(result["not_processed_ids"]),
            )

        if result["backup_restored"]:
            print("Recovery: orders.txt was restored from orders.bak.")
        else:
            print("Recovery: no backup restoration was performed.")

    print("=========================================\n")


def reset_orders_file():
    """Restore the starter data so the demonstrations can be repeated."""
    shutil.copy2(ORIGINAL_FILE, ORDERS_FILE)
    print("orders.txt has been reset to the original sample data.\n")


def main():
    """Show a small menu for the three required test cases and custom data."""
    examples_folder = PROJECT_FOLDER / "examples"
    batches = {
        "1": ("Typical batch", examples_folder / "typical_batch.txt"),
        "2": ("Boundary batch (zero amount)", examples_folder / "boundary_batch.txt"),
        "3": ("Invalid batch (negative amount)", examples_folder / "invalid_batch.txt"),
        "4": ("Your own batch", NEW_ORDERS_FILE),
    }

    while True:
        print("========== SAFEWRITE ORDER SYSTEM ==========")
        print("1. Run typical successful batch")
        print("2. Run boundary-value batch")
        print("3. Run invalid batch (shows backup recovery)")
        print("4. Run your own orders from new_orders.txt")
        print("5. Reset orders.txt to original sample data")
        print("6. Exit")
        choice = input("Choose an option (1-6): ").strip()

        if choice == "6":
            print("Program closed. Thank you!")
            break
        if choice == "5":
            try:
                reset_orders_file()
            except OSError as error:
                print("Could not reset the file:", error, "\n")
            continue
        if choice not in batches:
            print("Invalid choice. Please enter a number from 1 to 6.\n")
            continue

        description, batch_path = batches[choice]
        print(f"\nRunning: {description}")
        result = process_batch(batch_path)
        show_result(result)


if __name__ == "__main__":
    main()
