import random
import sqlite3
import sys
 
BLACK_SQUARE = "#"
EMPTY_CELL = "."
 
 
class CrosswordGrid:
    def __init__(self, size, black_squares=None):
        """
        size: side length of the square grid, e.g. 7 for a 7x7 grid
        black_squares: a list or set of (row, column) positions that are blocked
        """
        self.size = size
        self.black_squares = set(black_squares or [])
 
        self.clear()

        # after filling, this will map (row, column, direction) -> (word, definition)
        self.placed_words = {}
 
    def clear(self):
        """Remove all letters, leaving only empty cells and black squares."""
        # build an empty grid first, as a list of rows, each row a list of cells
        self.grid = []
        for row_number in range(self.size):
            new_row = [EMPTY_CELL for column_number in range(self.size)]
            self.grid.append(new_row)

        # then stamp the black squares into that empty grid
        for row, column in self.black_squares:
            self.grid[row][column] = BLACK_SQUARE

    # ----------------------------------------------------------------
    # Step 1: find slots
    # ----------------------------------------------------------------
    def find_slots(self, minimum_length=2):
        """Return a list of slots as (row, column, length, direction) tuples,
        where direction is either "across" or "down"."""
        slots = []
 
        # look for horizontal (across) runs of open cells, one row at a time
        for row in range(self.size):
            column = 0
            while column < self.size:
                if self.grid[row][column] == BLACK_SQUARE:
                    column = column + 1
                    continue
 
                start_column = column
                while column < self.size and self.grid[row][column] != BLACK_SQUARE:
                    column = column + 1
                length_of_run = column - start_column
 
                if length_of_run >= minimum_length:
                    slots.append((row, start_column, length_of_run, "across"))
 
        # look for vertical (down) runs of open cells, one column at a time
        for column in range(self.size):
            row = 0
            while row < self.size:
                if self.grid[row][column] == BLACK_SQUARE:
                    row = row + 1
                    continue
 
                start_row = row
                while row < self.size and self.grid[row][column] != BLACK_SQUARE:
                    row = row + 1
                length_of_run = row - start_row
 
                if length_of_run >= minimum_length:
                    slots.append((start_row, column, length_of_run, "down"))
 
        return slots
 
    def get_slot_cells(self, row, column, length, direction):
        """Return the list of (row, column) positions that this slot covers."""
        cells = []
        for step in range(length):
            if direction == "across":
                cells.append((row, column + step))
            else:
                cells.append((row + step, column))
        return cells
 
    # ----------------------------------------------------------------
    # Step 2: load words from the SQLite database
    # ----------------------------------------------------------------
    def load_words_from_database(self, database_path):
        """Read every row out of the "words" table and group the results
        by word length, since that is what decides which slot a word can
        go into.
 
        Returns a dictionary that looks like:
            {4: [("VODA", "..."), ("ATOM", "...")], 7: [("GLUKOZA", "...")]}
        """
        words_grouped_by_length = {}
 
        database_connection = sqlite3.connect(database_path)
        query_cursor = database_connection.execute(
            "SELECT word, length, definition FROM words"
        )
 
        for word, word_length, definition in query_cursor:
            if word_length not in words_grouped_by_length:
                words_grouped_by_length[word_length] = []
            words_grouped_by_length[word_length].append((word, definition))
 
        database_connection.close()
 
        return words_grouped_by_length
 
    # ----------------------------------------------------------------
    # Step 3: fill the grid
    # ----------------------------------------------------------------
    def word_fits_in_cells(self, cells, word):
        """Check whether 'word' can be written into these cells without
        clashing with a letter that a crossing word already placed there."""
        for position, letter in zip(cells, word):
            row, column = position
            letter_already_there = self.grid[row][column]
 
            if letter_already_there != EMPTY_CELL and letter_already_there != letter:
                return False  # this word disagrees with a letter already placed
 
        return True
 
    def fill_random(self, slots, words_grouped_by_length, seed=None, max_steps=1000):
        """Try to fill every slot, using backtracking: if a slot has no word
        that fits, undo the last word and try a different one.

        max_steps limits how many words are tried before giving up on this seed.

        Returns two lists: (filled_slots, unfilled_slots)
        """
        if seed is not None:
            random.seed(seed)

        # work on copies, so the caller's words are left unchanged
        words = {length: list(word_list)
                 for length, word_list in words_grouped_by_length.items()}
        for word_list in words.values():
            random.shuffle(word_list)

        self.clear()
        self.placed_words = {}
        used_words = set()
        steps = 0
        # the fullest state seen so far, shown if this seed fails
        best_grid = [row[:] for row in self.grid]
        best_placed = {}

        def search(remaining_slots):
            nonlocal steps, best_grid, best_placed
            if not remaining_slots:
                return True

            # pick the slot with the fewest words that still fit
            best_slot = None
            best_options = None
            for slot in remaining_slots:
                cells = self.get_slot_cells(*slot)
                options = [
                    (word, definition)
                    for word, definition in words.get(slot[2], [])
                    if word not in used_words and self.word_fits_in_cells(cells, word)
                ]
                if not options:
                    return False  # dead end, go back
                if best_options is None or len(options) < len(best_options):
                    best_slot, best_options = slot, options

            row, column, length, direction = best_slot
            cells = self.get_slot_cells(*best_slot)
            others = [slot for slot in remaining_slots if slot != best_slot]

            for word, definition in best_options:
                if steps >= max_steps:
                    return False
                steps += 1

                new_cells = [(r, c) for r, c in cells if self.grid[r][c] == EMPTY_CELL]
                for (r, c), letter in zip(cells, word):
                    self.grid[r][c] = letter
                used_words.add(word)
                self.placed_words[(row, column, direction)] = (word, definition)

                if len(self.placed_words) > len(best_placed):
                    best_grid = [grid_row[:] for grid_row in self.grid]
                    best_placed = dict(self.placed_words)

                if search(others):
                    return True

                # undo this word and try the next one
                for r, c in new_cells:
                    self.grid[r][c] = EMPTY_CELL
                used_words.remove(word)
                del self.placed_words[(row, column, direction)]

            return False

        if not search(list(slots)):
            self.grid, self.placed_words = best_grid, best_placed

        filled_slots = [s for s in slots if (s[0], s[1], s[3]) in self.placed_words]
        unfilled_slots = [s for s in slots if (s[0], s[1], s[3]) not in self.placed_words]
        return filled_slots, unfilled_slots

    def fill_best(self, slots, words_grouped_by_length, start_seed=1, max_attempts=10_000):
        """Try seed after seed until every slot is filled or max_attempts is
        reached. The grid is left holding the best attempt, meaning the one
        with the fewest unfilled slots.

        Returns: (filled_slots, unfilled_slots, best_seed)
        """
        best_attempt = None
        spinner = "|/-\\"

        for attempt, seed in enumerate(range(start_seed, start_seed + max_attempts)):
            # loading animation: \r moves back to the start of the same line
            sys.stdout.write(f"\r{spinner[attempt % 4]} Filling grid... seed {seed}")
            sys.stdout.flush()

            filled_slots, unfilled_slots = self.fill_random(
                slots, words_grouped_by_length, seed=seed
            )

            if best_attempt is None or len(unfilled_slots) < len(best_attempt[3]):
                best_attempt = (self.grid, self.placed_words,
                                filled_slots, unfilled_slots, seed)

            if not unfilled_slots:
                break

        sys.stdout.write("\r" + " " * 50 + "\r")  # erase the animation line

        self.grid, self.placed_words, filled_slots, unfilled_slots, best_seed = best_attempt
        return filled_slots, unfilled_slots, best_seed

    # ----------------------------------------------------------------
    # Save
    # ----------------------------------------------------------------
    def load_last_seed(self, file_path):
        """Return the seed of the last saved crossword, or 0 if there is none."""
        try:
            with open(file_path, encoding="utf-8") as saved_file:
                return int(saved_file.readline().split()[1])
        except FileNotFoundError:
            return 0

    def save(self, file_path, seed):
        """Write the seed, the grid and the clues, replacing the old file."""
        with open(file_path, "w", encoding="utf-8") as saved_file:
            saved_file.write(f"seed: {seed}\n\n{self}\n\n")
            for (row, column, direction), (word, definition) in self.placed_words.items():
                saved_file.write(f"({row},{column}) {direction:6} {word:10} - {definition}\n")

    # ----------------------------------------------------------------
    # Display
    # ----------------------------------------------------------------
    def __str__(self):
        lines_of_text = []
        for row in self.grid:
            lines_of_text.append(" ".join(row))
        return "\n".join(lines_of_text)

    def display(self, filled_slots, unfilled_slots):
        """Print the grid, a short summary and every placed word with its clue."""
        print(self)
        print()
        print(f"Filled {len(filled_slots)} slots, {len(unfilled_slots)} left empty.")
        print()

        for (row, column, direction), (word, definition) in self.placed_words.items():
            print(f"({row},{column}) {direction:6} {word:10} - {definition}")