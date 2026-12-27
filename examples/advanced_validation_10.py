import asyncio


async def fetch_data(name, delay):
    await asyncio.sleep(delay)
    return f"Data from {name}"


async def process_data(name):
    result = await fetch_data(name, 1)
    return result.upper()


async def fetch_multiple():
    tasks = [
        fetch_data("Server A", 1),
        fetch_data("Server B", 2),
        fetch_data("Server C", 1),
    ]

    results = await asyncio.gather(*tasks)
    return results


async def main():
    first_result = await process_data("Primary Server")
    multiple_results = await fetch_multiple()

    print(first_result)
    print(multiple_results)


if __name__ == "__main__":
    asyncio.run(main())