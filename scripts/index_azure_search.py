"""Create an Azure Search index and load the repository's approved PDF corpus.

This command creates a new index and refuses to overwrite an existing one.
Run it explicitly after configuring the Foundry embedding and Search settings.
"""

from time import sleep

from supplychain_copilot.rag.azure_search import create_index, index_chunks
from supplychain_copilot.rag.documents import load_document_chunks


def main() -> None:
    chunks = load_document_chunks()
    create_index()
    for start in range(0, len(chunks), 20):
        if start:
            sleep(61)
        count = index_chunks(chunks[start : start + 20])
        print(f"Indexed {start + count} of {len(chunks)} chunks")


if __name__ == "__main__":
    main()
