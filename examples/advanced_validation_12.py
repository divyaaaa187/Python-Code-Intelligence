audit_log = []


class InsufficientStockError(Exception):
    pass


class UnknownProductError(Exception):
    pass


def audit(func):
    def wrapper(*args, **kwargs):
        audit_log.append(func.__name__)
        return func(*args, **kwargs)

    return wrapper


def make_tax_calculator(rate):
    def calculate_tax(amount):
        return amount * rate

    return calculate_tax


class Product:
    def __init__(self, name, price, stock):
        self.name = name
        self.price = price
        self.stock = stock

    def reduce_stock(self, quantity):
        if quantity > self.stock:
            return False

        self.stock -= quantity
        return True


class Customer:
    def __init__(self, name):
        self.name = name
        self.orders = []

    def add_order(self, order):
        self.orders.append(order)


class PremiumCustomer(Customer):
    def __init__(self, name, discount):
        super().__init__(name)
        self.discount = discount

    def calculate_discount(self, amount):
        return amount * self.discount / 100


class Order:
    def __init__(self, customer):
        self.customer = customer
        self.items = []
        self.total = 0

    def add_item(self, product, quantity):
        if not product.reduce_stock(quantity):
            return False

        item_total = product.price * quantity

        self.items.append((product, quantity))
        self.total += item_total

        return True

    def calculate_total(self):
        if isinstance(self.customer, PremiumCustomer):
            discount = self.customer.calculate_discount(
                self.total
            )
            return self.total - discount

        return self.total


class Store:
    def __init__(self):
        self.inventory = {}
        self.customers = []

    def add_product(self, product):
        self.inventory[product.name.upper()] = product

    def get_product(self, name):
        product = self.inventory.get(name.upper())

        if product is None:
            raise UnknownProductError(
                f"Unknown product: {name}"
            )

        return product

    def register_customer(self, customer):
        self.customers.append(customer)

    def get_low_stock_products(self, threshold):
        for product in self.inventory.values():
            if product.stock <= threshold:
                yield product.name


@audit
def process_purchase(store, customer, product_name,
                     quantity, tax_calculator):

    product = store.get_product(product_name)

    order = Order(customer)

    if not order.add_item(product, quantity):
        raise InsufficientStockError(
            f"Insufficient stock for {product.name}"
        )

    customer.add_order(order)

    discounted_total = order.calculate_total()
    tax = tax_calculator(discounted_total)

    return discounted_total + tax


def main():
    store = Store()

    laptop = Product("Laptop", 50000, 5)
    mouse = Product("Mouse", 1500, 10)

    customer = PremiumCustomer("Alex", 10)
    customer_alias = customer

    store.add_product(laptop)
    store.add_product(mouse)

    store.register_customer(customer)

    tax_calculator = make_tax_calculator(0.05)

    requests = [
        ("Laptop", 2),
        ("Mouse", 3),
        ("Laptop", 10),
        ("Keyboard", 1)
    ]

    purchase_totals = []
    attempts = 0

    for product_name, quantity in requests:
        try:
            amount = process_purchase(
                store,
                customer_alias,
                product_name,
                quantity,
                tax_calculator
            )

            purchase_totals.append(amount)

        except (InsufficientStockError,
                UnknownProductError) as error:

            print("Purchase failed:", error)

        finally:
            attempts += 1
            print("Attempt completed")

    order_totals = [
        order.calculate_total()
        for order in customer.orders
    ]

    low_stock = list(
        store.get_low_stock_products(5)
    )

    print("Purchase totals:", purchase_totals)
    print("Total revenue:", sum(purchase_totals))

    print(
        "Remaining stock:",
        {
            name: product.stock
            for name, product in store.inventory.items()
        }
    )

    print("Customer orders:", len(customer.orders))
    print("Order totals:", order_totals)
    print("Low stock:", low_stock)
    print("Total attempts:", attempts)
    print("Audit calls:", len(audit_log))


if __name__ == "__main__":
    main()