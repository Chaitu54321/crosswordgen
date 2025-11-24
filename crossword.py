# crossword.py
GRID = 20

def empty_grid():
    return [[None for _ in range(GRID)] for _ in range(GRID)]

def find_intersections(a, b):
    matches=[]
    for i,ca in enumerate(a):
        for j,cb in enumerate(b):
            if ca == cb:
                matches.append((i,j))
    return matches

def can_place(grid, word, row, col, horizontal):
    length = len(word)
    
    # Check bounds
    if horizontal:
        if col < 0 or col + length > GRID: return False
        if row < 0 or row >= GRID: return False
    else:
        if row < 0 or row + length > GRID: return False
        if col < 0 or col >= GRID: return False

    # Check cell immediately before
    if horizontal:
        if col > 0 and grid[row][col-1] is not None: return False
    else:
        if row > 0 and grid[row-1][col] is not None: return False

    # Check cell immediately after
    if horizontal:
        if col + length < GRID and grid[row][col+length] is not None: return False
    else:
        if row + length < GRID and grid[row+length][col] is not None: return False

    for i, ch in enumerate(word):
        r = row + (0 if horizontal else i)
        c = col + (i if horizontal else 0)

        cell = grid[r][c]
        
        if cell is not None:
            # Intersection point
            if cell['char'] != ch:
                return False
        else:
            # Empty cell, check neighbors
            # If horizontal, check up/down
            if horizontal:
                if r > 0 and grid[r-1][c] is not None: return False
                if r < GRID - 1 and grid[r+1][c] is not None: return False
            else: # Vertical, check left/right
                if c > 0 and grid[r][c-1] is not None: return False
                if c < GRID - 1 and grid[r][c+1] is not None: return False
                
    return True

def place(grid, word, row, col, horizontal):
    for i,ch in enumerate(word):
        r = row + (0 if horizontal else i)
        c = col + (i if horizontal else 0)
        if grid[r][c] is None:
            grid[r][c] = {'char': ch, 'num': None}

def generate(word_data):
    # word_data is list of dicts: {'question': q, 'answer': a}
    # Sort by length of answer
    word_data.sort(key=lambda x: len(x['answer']), reverse=True)
    
    words = [w['answer'].upper() for w in word_data]
    
    grid = empty_grid()
    placed_words = [] # list of (word_obj, row, col, horizontal)

    # Place first word
    if not word_data:
        return grid, [], []

    first = word_data[0]
    first_ans = first['answer'].upper()
    row, col = GRID//2, GRID//2 - len(first_ans)//2
    place(grid, first_ans, row, col, True)
    placed_words.append({'word': first, 'row': row, 'col': col, 'horizontal': True})

    for w_obj in word_data[1:]:
        w_ans = w_obj['answer'].upper()
        placed_flag = False
        
        # Try to intersect with already placed words
        for p_info in placed_words:
            p_ans = p_info['word']['answer'].upper()
            p_row, p_col, p_hor = p_info['row'], p_info['col'], p_info['horizontal']
            
            intersections = find_intersections(p_ans, w_ans)
            for i1, i2 in intersections:
                if p_hor: # Existing is horizontal, try vertical
                    r = p_row - i2
                    c = p_col + i1
                    if can_place(grid, w_ans, r, c, False):
                        place(grid, w_ans, r, c, False)
                        placed_words.append({'word': w_obj, 'row': r, 'col': c, 'horizontal': False})
                        placed_flag = True
                        break
                else: # Existing is vertical, try horizontal
                    r = p_row + i1
                    c = p_col - i2
                    if can_place(grid, w_ans, r, c, True):
                        place(grid, w_ans, r, c, True)
                        placed_words.append({'word': w_obj, 'row': r, 'col': c, 'horizontal': True})
                        placed_flag = True
                        break
            if placed_flag:
                break
        
        # If not placed via intersection, try to place arbitrarily (not ideal for crossword but fallback)
        if not placed_flag:
             # Simple scan (expensive but functional for small sets)
            for r in range(GRID):
                for c in range(GRID):
                    # Try horizontal
                    if can_place(grid, w_ans, r, c, True):
                        place(grid, w_ans, r, c, True)
                        placed_words.append({'word': w_obj, 'row': r, 'col': c, 'horizontal': True})
                        placed_flag = True
                        break
                if placed_flag: break

    # Assign numbers
    # We iterate grid top-left to bottom-right.
    # If a cell is the start of a word, it gets a number.
    counter = 1
    clues = [] # {'number': 1, 'question': '...', 'direction': 'across'/'down', 'row': r, 'col': c}

    # Map to quickly find which word starts at r,c
    # There might be two words starting at same cell (one across, one down)
    
    # Re-organize placed_words for easy lookup
    # But actually, we can just iterate the placed_words list and assign numbers?
    # No, standard crossword numbering is spatial.
    
    for r in range(GRID):
        for c in range(GRID):
            cell = grid[r][c]
            if cell:
                # Check if it's a start of a word
                starts_across = False
                starts_down = False
                
                # Check across: Left is empty or boundary, Right has content
                if (c == 0 or grid[r][c-1] is None) and (c+1 < GRID and grid[r][c+1] is not None):
                     # Verify it corresponds to a placed word (to get the question)
                     # We need to find which word starts here horizontally
                     for pw in placed_words:
                         if pw['row'] == r and pw['col'] == c and pw['horizontal']:
                             starts_across = True
                             clues.append({
                                 'number': counter,
                                 'question': pw['word']['question'],
                                 'direction': 'Across',
                                 'answer': pw['word']['answer'],
                                 'row': r,
                                 'col': c
                             })
                             break
                
                # Check down: Top is empty or boundary, Bottom has content
                if (r == 0 or grid[r-1][c] is None) and (r+1 < GRID and grid[r+1][c] is not None):
                    for pw in placed_words:
                         if pw['row'] == r and pw['col'] == c and not pw['horizontal']:
                             starts_down = True
                             clues.append({
                                 'number': counter,
                                 'question': pw['word']['question'],
                                 'direction': 'Down',
                                 'answer': pw['word']['answer'],
                                 'row': r,
                                 'col': c
                             })
                             break

                if starts_across or starts_down:
                    cell['num'] = counter
                    counter += 1

    return grid, clues
