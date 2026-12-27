class FileManager:
    def __init__(self, filename):
        self.filename = filename
        self.file = None

    def __enter__(self):
        self.file = open(self.filename, "w")
        return self.file

    def __exit__(self, exc_type, exc_value, traceback):
        if self.file:
            self.file.close()

        return False


def write_data(filename, data):
    with FileManager(filename) as file:
        for item in data:
            file.write(item + "\n")

    return len(data)


def read_data(filename):
    with open(filename, "r") as file:
        contents = file.readlines()

    return contents


def process_file(filename):
    try:
        count = write_data(filename, ["Python", "AI", "Data Science"])
        contents = read_data(filename)

        return count, contents

    except OSError as error:
        print("File error:", error)
        return 0, []

    finally:
        print("File processing completed")


def main():
    filename = "outputs/context_test.txt"

    count, contents = process_file(filename)

    print("Lines written:", count)
    print("File contents:", contents)


if __name__ == "__main__":
    main()