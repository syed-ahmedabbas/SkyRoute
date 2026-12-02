
class MinHeap:

    def __init__(self):
        self.heap = []

    # Get parent index
    def parent(self, index):
        return (index - 1) // 2

    # Get left child index
    def left_child(self, index):
        return (2 * index) + 1

    # Get right child index
    def right_child(self, index):
        return (2 * index) + 2

    # Swap two elements
    def swap(self, i, j):
        self.heap[i], self.heap[j] = self.heap[j], self.heap[i]

    # Insert a new element
    def insert(self, value):

        self.heap.append(value)

        current = len(self.heap) - 1

        # Move element upward
        while current > 0:

            parent = self.parent(current)

            if self.heap[current] < self.heap[parent]:

                self.swap(current, parent)

                current = parent

            else:
                break

    # Get the minimum element
    def get_min(self):

        if len(self.heap) == 0:
            return None

        return self.heap[0]

    # Remove and return minimum element
    def extract_min(self):

        if len(self.heap) == 0:
            return None

        if len(self.heap) == 1:
            return self.heap.pop()

        minimum = self.heap[0]

        self.heap[0] = self.heap.pop()

        self.heapify_down(0)

        return minimum

    # Maintain heap property downward
    def heapify_down(self, index):

        smallest = index

        left = self.left_child(index)
        right = self.right_child(index)

        if left < len(self.heap):

            if self.heap[left] < self.heap[smallest]:
                smallest = left

        if right < len(self.heap):

            if self.heap[right] < self.heap[smallest]:
                smallest = right

        if smallest != index:

            self.swap(index, smallest)

            self.heapify_down(smallest)

    # Build heap from an existing list
    def build_heap(self, values):

        self.heap = values.copy()

        start = (len(self.heap) // 2) - 1

        for i in range(start, -1, -1):

            self.heapify_down(i)

    # Display heap
    def display(self):

        print("Min Heap:", self.heap)

    # Check whether heap is empty
    def is_empty(self):

        return len(self.heap) == 0

    # Get heap size
    def size(self):

        return len(self.heap)
