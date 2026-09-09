from datasets import load_dataset


def load_codesearchnet():
    dataset = load_dataset(
        "Nan-Do/code-search-net-python"
    )

    return dataset


if __name__ == "__main__":
    dataset = load_codesearchnet()

    print(dataset)