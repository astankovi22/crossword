import model as mod

SAVE_PATH = "last_crossword.txt"

if __name__ == "__main__":
    grid_size = 7
    black_squares = {
        (0, 0), (0, 6), (6, 0),
        (1, 1), (1, 3), (1, 5),
        (3, 1), (3, 3), (3, 5),
        (5, 1), (5, 3), (5, 5),
    }
    grid = mod.CrosswordGrid(grid_size, black_squares)

    # 1. find slots
    slots = grid.find_slots()

    # 2. load words
    words = grid.load_words_from_database("words.db")

    # 3. fill, continuing after the last saved seed so each run is new
    start_seed = grid.load_last_seed(SAVE_PATH) + 1
    filled_slots, unfilled_slots, seed = grid.fill_best(slots, words, start_seed)

    # 4. display
    print(f"Best attempt: seed {seed}")
    grid.display(filled_slots, unfilled_slots)

    # 5. save, only if the whole grid was filled
    if not unfilled_slots:
        grid.save(SAVE_PATH, seed)
        print(f"\nSaved to {SAVE_PATH}")