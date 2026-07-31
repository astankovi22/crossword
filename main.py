import model as mod

size = 7
grid = [[0 for _ in range(size)] for _ in range(size)]


rijec = "CAT"

for i in range(len(rijec)):
    grid[0][i] =rijec[i]


print(grid)