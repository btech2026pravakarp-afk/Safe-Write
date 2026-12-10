# SafeWrite – Order Processing with Backup and Recovery

**Case Study 101 | Programming Fundamentals with Python**

This is a simple, working Python project for the SafeWrite case study. It updates a store's `orders.txt` file safely. Before writing, the program creates `orders.bak`. If an invalid order or another error occurs during the update, it restores the backup.

## 1. What is included?

```text
SafeWrite_Order_Processing_Project/
│
├── main.py                    # Main Python program
├── orders.txt                 # Live order file used by the program
├── orders_original.txt        # Starter data used by the Reset option
├── orders.bak                 # Created automatically when a batch runs
├── new_orders.txt             # File you can edit for your own batch
├── README.md                  # Setup and running instructions
├── PROJECT_EXPLANATION.md     # Easy explanation and viva preparation
│
├── examples/
│   ├── typical_batch.txt      # Normal valid orders
│   ├── boundary_batch.txt     # Includes amount = 0
│   └── invalid_batch.txt      # Includes a negative amount
│
└── tests/
    └── test_order_processor.py # Automated tests
```

`orders.bak` is generated automatically. It does not need to be created manually.

## 2. Requirements

- Python 3.8 or newer
- No external Python packages are required.
- The files and folders above must stay together in the same project folder.

## 3. How to run

1. Extract the ZIP file.
2. Open the extracted `SafeWrite_Order_Processing_Project` folder.
3. Open a terminal or command prompt in that folder.
4. Run:

   ```bash
   python main.py
   ```

   On some computers, use `python3 main.py` instead.

5. Choose an option from the menu:

   | Option | What it does |
   |---|---|
   | 1 | Runs a normal successful batch. |
   | 2 | Runs a boundary test. An amount of `0` is accepted. |
   | 3 | Runs a batch with a negative amount to demonstrate recovery. |
   | 4 | Reads your own batch from `new_orders.txt`. |
   | 5 | Resets `orders.txt` to the original three sample orders. |
   | 6 | Exits the program. |

For a clear classroom demonstration, choose **1**, then **3**. Option 1 shows a successful update. Option 3 writes one valid new order, reaches a negative amount, raises an error, and restores the original file from the backup.

## 4. How to add your own orders

Open `new_orders.txt` in a text editor. Keep the first line exactly as shown and add one order per line:

```text
order_id,customer,amount
2001,Anaya,650.00
2002,Kabir,125.50
```

Save the file, run `python main.py`, and choose option **4**. Use a new order ID that is not already in `orders.txt`.

The amount must be numeric and cannot be negative. An amount of zero is allowed. Do not remove the commas or the header row.

## 5. Run the automated tests

From the project folder, run:

```bash
python -m unittest discover -s tests -v
```

The tests check a normal batch, a zero-amount boundary case, a negative-amount failure with backup restoration, and a non-numeric amount.

## 6. Important files

- **`main.py`** contains the program and the menu.
- **`orders.txt`** is the file the program updates.
- **`orders.bak`** is the backup made before an update. It is replaced with the latest backup each time a batch starts.
- **`orders_original.txt`** is a separate starter copy used by the Reset option. It is not the recovery backup.
- **`examples/`** contains the three required demonstration input sets.

## 7. Important note about the backup

This case study demonstrates recovery from Python errors that the program can catch, such as a negative order amount. A real sudden power loss may stop the computer before Python can run its `except` block. For a production store, a database or a more advanced atomic-write and recovery design would be safer.
