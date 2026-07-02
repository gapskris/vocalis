from qdrant_client import QdrantClient
import json

client = QdrantClient(url="http://localhost:6333")

def dump_abac_info():
    print("=== Qdrant Diagnostics ===")
    collections = client.get_collections().collections
    print(f"Collections: {[c.name for c in collections]}")
    
    col_name = "abac_test_tenant"
    if col_name not in [c.name for c in collections]:
        print(f"ERROR: Collection {col_name} does not exist!")
        # Check if they are in the shared collection
        col_name = "rag_docs"
        print(f"Checking shared collection: {col_name}")

    try:
        count = client.count(collection_name=col_name).count
        print(f"Point count in {col_name}: {count}")
        
        points = client.scroll(
            collection_name=col_name,
            limit=5,
            with_payload=True,
            with_vectors=False
        )[0]
        
        for p in points:
            print(f"\nPoint ID: {p.id}")
            print(f"Payload: {json.dumps(p.payload, indent=2)}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    dump_abac_info()
