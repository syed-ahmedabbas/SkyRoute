
from data_structures.min_heap import MinHeap


heap = MinHeap()

print("\n===== MIN HEAP TESTING =====")

# Test 1: Insertion
print("\n1. Testing Insertion")

heap.insert(40)
heap.insert(20)
heap.insert(30)
heap.insert(10)
heap.insert(50)

heap.display()

assert heap.get_min() == 10

print("Insertion test passed!")


# Test 2: Extract Minimum
print("\n2. Testing Extract Minimum")

minimum = heap.extract_min()

print("Extracted:", minimum)

heap.display()

assert minimum == 10
assert heap.get_min() == 20

print("Extraction test passed!")


# Test 3: Multiple extractions
print("\n3. Testing Sorted Extraction")

result = []

while not heap.is_empty():

    result.append(heap.extract_min())

print("Extracted elements:", result)

assert result == [20, 30, 40, 50]

print("Sorted extraction test passed!")


# Test 4: Build Heap
print("\n4. Testing Build Heap")

heap.build_heap([50, 30, 40, 10, 20])

heap.display()

assert heap.get_min() == 10

print("Build heap test passed!")


print("\nALL MIN HEAP TESTS PASSED!")
