class MinHeap:
    def __init__(self):
        self.data =[]
    def push(self, value):
        self.data.append(value)
        index = len(self.data) -1
        while index > 0:
            parent = (index -1)//2
            if self.data[index] < self.data[parent]:
                self.data[index] ,self.data[parent] = self.data[parent] ,self.data[index]
                index = parent
            else:
                break

    def _sift_down(self,index):
        while True:
            left = 2 * index +1
            right =left + 1
            if left >= len(self.data):
                break
            smaller = left
            if right < len(self.data) and self.data[right] <self.data[left]:
                smaller = right
            if self.data[smaller] < self.data[index]:
                self.data[index], self.data[smaller] = self.data[smaller], self.data[index]
                index = smaller
            else:
                break

    def pop_min(self):
        if not self.data:
            return IndexError("data is empty")

        minimum = self.data[0]
        last = self .data.pop()
        if not self.data:
            return minimum
        self.data[0] = last

        index = 0
        while True:
            left = 2*index + 1
            right = left + 1
            if left >= len(self.data):
                break
            smaller = left
            if right < len(self.data) and self.data[right] < self.data[left]:
                smaller = right
            if self.data[smaller] < self.data[index]:
                self.data[index], self.data[smaller] = self.data[smaller], self.data[index]
                index =smaller
            else:
                break
        return minimum

    def build(self,values):
        self.data = list(values)
        for index in range(len(self.data) // 2 -1 ,-1 ,-1):
            self._sift_down(index)





