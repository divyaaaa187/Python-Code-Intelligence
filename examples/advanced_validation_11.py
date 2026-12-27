class Product:
    def __init__(self, name, price, stock):
        self.name = name
        self.price = price
        self.stock = stock

    def reduce_stock(self, quantity):
        if quantity <= self.stock:
            self.stock -= quantity
            return True
        return False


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
        if product.reduce_stock(quantity):
            item_total = product.price * quantity
            self.items.append((product, quantity))
            self.total += item_total
            return True
        return False

    def calculate_total(self):
        if isinstance(self.customer, PremiumCustomer):
            discount = self.customer.calculate_discount(self.total)
            return self.total - discount

        return self.total


class Store:
    def __init__(self):
        self.products = {}
        self.customers = []

    def add_product(self, product):
        self.products[product.name] = product

    def register_customer(self, customer):
        self.customers.append(customer)

    def create_order(self, customer):
        order = Order(customer)
        customer.add_order(order)
        return order


def process_purchase(store, customer, product_name, quantity):
    product = store.products[product_name]
    order = store.create_order(customer)

    successful = order.add_item(product, quantity)

    if successful:
        final_amount = order.calculate_total()
        return final_amount

    return 0


def main():
    store = Store()

    laptop = Product("Laptop", 60000, 5)
    mouse = Product("Mouse", 1000, 20)

    customer = PremiumCustomer("Alex", 10)

    store.add_product(laptop)
    store.add_product(mouse)
    store.register_customer(customer)

    first_amount = process_purchase(
        store, customer, "Laptop", 2
    )

    second_amount = process_purchase(
        store, customer, "Mouse", 3
    )

    print("First purchase:", first_amount)
    print("Second purchase:", second_amount)
    print("Remaining laptop stock:", laptop.stock)
    print("Remaining mouse stock:", mouse.stock)
    print("Customer orders:", len(customer.orders))


if __name__ == "__main__":
    main()