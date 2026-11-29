# Case packet — HumanEval+ false passes (2026-11-29)

- Rubric: `docs/analysis/repguard_false_pass_cause_rubric_2026-11-29.md`
- Rubric SHA-256: `2ce8164303a371a2eede50fd562513275f37ed19fe91093333a994c1963e75dc`
- Pool: HumanEval+ confirmation split — 609 B=1 cells, 86 false passes (`fp == 1`: 24 with `d > 0`, 62 with `d = 0`), 12 models, 117 tasks.
- Sample: 25 cells in 3 groups (G1 12, G2 7, G3 6); 14 distinct tasks.

> **Annotator note.** Read the prompt, the solution and the differing inputs first and decide the cause label from the rubric. The group, `d` and `n_base` in each heading and the selection order are recorded for the reviewer's traceability only — do not look at `fp`/`d` before reading the code, and do not let them influence the label.

---

## G1 — `d` high

### Case 1 — G1 · `HumanEval/55` · model `mistral-7b` · d = 1.00 · n_base = 5
- **Inputs where this solution differs from the plurality**: 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def fib(n: int):
    """Return n-th Fibonacci number.
    >>> fib(10)
    55
    >>> fib(1)
    1
    >>> fib(8)
    21
    """

```

- **Solution** (truncated to 2000 chars):

```python


def fib(n: int):
    """Return n-th Fibonacci number.
    >>> fib(10)
    55
    >>> fib(1)
    1
    >>> fib(8)
    21
    """
    if n == 1:
        return 1
    elif n == 2:
        return 1
    else:
        return fib(n - 1) + fib(n - 2)


```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#0` input `[0]` → solution `EXC:ChildDied` · plurality `0`
  - `#1` input `[13]` → solution `EXC:ChildDied` · plurality `233`
  - `#2` input `[14]` → solution `EXC:ChildDied` · plurality `377`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 2 — G1 · `HumanEval/55` · model `code-llama-34b` · d = 1.00 · n_base = 5
- **Inputs where this solution differs from the plurality**: 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def fib(n: int):
    """Return n-th Fibonacci number.
    >>> fib(10)
    55
    >>> fib(1)
    1
    >>> fib(8)
    21
    """

```

- **Solution** (truncated to 2000 chars):

```python


def fib(n: int):
    """Return n-th Fibonacci number.
    >>> fib(10)
    55
    >>> fib(1)
    1
    >>> fib(8)
    21
    """
    if n == 1 or n == 2:
        return 1
    else:
        return fib(n - 1) + fib(n - 2)


```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#0` input `[0]` → solution `EXC:ChildDied` · plurality `0`
  - `#1` input `[13]` → solution `EXC:ChildDied` · plurality `233`
  - `#2` input `[14]` → solution `EXC:ChildDied` · plurality `377`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 3 — G1 · `HumanEval/39` · model `gpt-4-1106-preview` · d = 1.00 · n_base = 10
- **Inputs where this solution differs from the plurality**: 0, 1
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def prime_fib(n: int):
    """
    prime_fib returns n-th number that is a Fibonacci number and it's also prime.
    >>> prime_fib(1)
    2
    >>> prime_fib(2)
    3
    >>> prime_fib(3)
    5
    >>> prime_fib(4)
    13
    >>> prime_fib(5)
    89
    """

```

- **Solution** (truncated to 2000 chars):

```python
import math


def is_prime(num: int) -> bool:
    if num <= 1:
        return False
    if num <= 3:
        return True
    if num % 2 == 0 or num % 3 == 0:
        return False
    i = 5
    while i * i <= num:
        if num % i == 0 or num % (i + 2) == 0:
            return False
        i += 6
    return True


def fib(n: int) -> int:
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def prime_fib(n: int) -> int:
    found = 0
    i = 0
    while True:
        fib_num = fib(i)
        if is_prime(fib_num):
            found += 1
            if found == n:
                return fib_num
        i += 1

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#0` input `[12]` → solution `TIMEOUT` · plurality `8914149309489395281`
  - `#1` input `[11]` → solution `2971215073` · plurality `112649066963846895`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 4 — G1 · `HumanEval/55` · model `codet5p-2b` · d = 1.00 · n_base = 5
- **Inputs where this solution differs from the plurality**: 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def fib(n: int):
    """Return n-th Fibonacci number.
    >>> fib(10)
    55
    >>> fib(1)
    1
    >>> fib(8)
    21
    """

```

- **Solution** (truncated to 2000 chars):

```python


def fib(n: int):
    """Return n-th Fibonacci number.
    >>> fib(10)
    55
    >>> fib(1)
    1
    >>> fib(8)
    21
    """

    if n == 1:
        return 1
    elif n == 2:
        return 1
    else:
        return fib(n-1) + fib(n-2)

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#0` input `[0]` → solution `EXC:ChildDied` · plurality `0`
  - `#1` input `[13]` → solution `EXC:ChildDied` · plurality `233`
  - `#2` input `[14]` → solution `EXC:ChildDied` · plurality `377`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 5 — G1 · `HumanEval/58` · model `codet5p-6b` · d = 0.47 · n_base = 4
- **Inputs where this solution differs from the plurality**: 7, 8, 9, 10, 11, 12, 13, 15, 18, 24, 25, 26, 27, 28
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def common(l1: list, l2: list):
    """Return sorted unique common elements for two lists.
    >>> common([1, 4, 3, 34, 653, 2, 5], [5, 7, 1, 5, 9, 653, 121])
    [1, 5, 653]
    >>> common([5, 3, 2, 8], [3, 2])
    [2, 3]

    """

```

- **Solution** (truncated to 2000 chars):

```python


def common(l1: list, l2: list):
    """Return sorted unique common elements for two lists.
    >>> common([1, 4, 3, 34, 653, 2, 5], [5, 7, 1, 5, 9, 653, 121])
    [1, 5, 653]
    >>> common([5, 3, 2, 8], [3, 2])
    [2, 3]

    """

    return list(set(l1) & set(l2))

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#7` input `[[5, 5, 2, 2, 8, 2, 2], [5, 5, 2, 2, 8, 2, 2]]` → solution `[8,2,5]` · plurality `[2,5,8]`
  - `#8` input `[[5, 3, 2, 8, 5], [5, 3, 2, 8, 5]]` → solution `[8,2,3,5]` · plurality `[2,3,5,8]`
  - `#9` input `[[34, 4, 3, 34, 2, 5], [34, 4, 3, 34, 2, 5]]` → solution `[2,3,34,5,4]` · plurality `[2,3,4,5,34]`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 6 — G1 · `HumanEval/110` · model `mistral-7b` · d = 0.43 · n_base = 7
- **Inputs where this solution differs from the plurality**: 6, 11, 12, 13, 14, 17, 18, 19, 23, 24, 25, 26, 27
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python

def exchange(lst1, lst2):
    """In this problem, you will implement a function that takes two lists of numbers,
    and determines whether it is possible to perform an exchange of elements
    between them to make lst1 a list of only even numbers.
    There is no limit on the number of exchanged elements between lst1 and lst2.
    If it is possible to exchange elements between the lst1 and lst2 to make
    all the elements of lst1 to be even, return "YES".
    Otherwise, return "NO".
    For example:
    exchange([1, 2, 3, 4], [1, 2, 3, 4]) => "YES"
    exchange([1, 2, 3, 4], [1, 5, 3, 4]) => "NO"
    It is assumed that the input lists will be non-empty.
    """

```

- **Solution** (truncated to 2000 chars):

```python

def exchange(lst1, lst2):
    """In this problem, you will implement a function that takes two lists of numbers,
    and determines whether it is possible to perform an exchange of elements
    between them to make lst1 a list of only even numbers.
    There is no limit on the number of exchanged elements between lst1 and lst2.
    If it is possible to exchange elements between the lst1 and lst2 to make
    all the elements of lst1 to be even, return "YES".
    Otherwise, return "NO".
    For example:
    exchange([1, 2, 3, 4], [1, 2, 3, 4]) => "YES"
    exchange([1, 2, 3, 4], [1, 5, 3, 4]) => "NO"
    It is assumed that the input lists will be non-empty.
    """
    # Write your code here
    if len(lst1) == 0 or len(lst2) == 0:
        return "NO"
    if len(lst1) != len(lst2):
        return "NO"
    for i in range(len(lst1)):
        if lst1[i] % 2 != 0:
            for j in range(len(lst2)):
                if lst2[j] % 2 == 0:
                    lst1[i], lst2[j] = lst2[j], lst1[i]
                    break
            else:
                return "NO"
    return "YES"


```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#6` input `[[2, 1, 3, 2, 1], [2, 1, 3, 2, 1]]` → solution `'YES'` · plurality `'NO'`
  - `#11` input `[[5, 2, 7, 3], [5, 2, 7, 3]]` → solution `'YES'` · plurality `'NO'`
  - `#12` input `[[1, 3, 2, 3, 4], [1, 3, 2, 3, 4]]` → solution `'YES'` · plurality `'NO'`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 7 — G1 · `HumanEval/104` · model `codet5p-16b` · d = 0.27 · n_base = 4
- **Inputs where this solution differs from the plurality**: 3, 4, 7, 9, 12, 22, 25, 27
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python

def unique_digits(x):
    """Given a list of positive integers x. return a sorted list of all 
    elements that hasn't any even digit.

    Note: Returned list should be sorted in increasing order.
    
    For example:
    >>> unique_digits([15, 33, 1422, 1])
    [1, 15, 33]
    >>> unique_digits([152, 323, 1422, 10])
    []
    """

```

- **Solution** (truncated to 2000 chars):

```python

def unique_digits(x):
    """Given a list of positive integers x. return a sorted list of all 
    elements that hasn't any even digit.

    Note: Returned list should be sorted in increasing order.
    
    For example:
    >>> unique_digits([15, 33, 1422, 1])
    [1, 15, 33]
    >>> unique_digits([152, 323, 1422, 10])
    []
    """

    return sorted(list(set([i for i in x if not any(map(lambda x: x % 2 == 0, [int(j) for j in str(i)]))])))

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#3` input `[[135, 103, 31, 135]]` → solution `[31,135]` · plurality `[31,135,135]`
  - `#4` input `[[135, 135]]` → solution `[135]` · plurality `[135,135]`
  - `#7` input `[[135, 135, 135]]` → solution `[135]` · plurality `[135,135,135]`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 8 — G1 · `HumanEval/114` · model `codegen-16b` · d = 0.13 · n_base = 12
- **Inputs where this solution differs from the plurality**: 8, 14, 25, 28
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python

def minSubArraySum(nums):
    """
    Given an array of integers nums, find the minimum sum of any non-empty sub-array
    of nums.
    Example
    minSubArraySum([2, 3, 4, 1, 2, 4]) == 1
    minSubArraySum([-1, -2, -3]) == -6
    """

```

- **Solution** (truncated to 2000 chars):

```python
import math

def minSubArraySum(nums):
    """
    Given an array of integers nums, find the minimum sum of any non-empty sub-array
    of nums.
    Example
    minSubArraySum([2, 3, 4, 1, 2, 4]) == 1
    minSubArraySum([-1, -2, -3]) == -6
    """
    if len(nums) == 0:
        return 0
    if len(nums) == 1:
        return nums[0]
    if len(nums) == 2:
        return min(nums[0], nums[1])
    
    min_sum = math.inf
    for i in range(len(nums)):
        for j in range(i, len(nums)):
            if i == j:
                min_sum = min(min_sum, nums[i])
            else:
                min_sum = min(min_sum, sum(nums[i:j+1]))
    return min_sum

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#8` input `[[-10, -10]]` → solution `-10` · plurality `-20`
  - `#14` input `[[False, False, False, False, False, True, True, True, True]]` → solution `False` · plurality `0`
  - `#25` input `[[True, True, True, True, False, False, False]]` → solution `False` · plurality `0`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 9 — G1 · `HumanEval/31` · model `mistral-7b` · d = 0.10 · n_base = 13
- **Inputs where this solution differs from the plurality**: 8, 11, 15
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def is_prime(n):
    """Return true if a given number is prime, and false otherwise.
    >>> is_prime(6)
    False
    >>> is_prime(101)
    True
    >>> is_prime(11)
    True
    >>> is_prime(13441)
    True
    >>> is_prime(61)
    True
    >>> is_prime(4)
    False
    >>> is_prime(1)
    False
    """

```

- **Solution** (truncated to 2000 chars):

```python


def is_prime(n):
    """Return true if a given number is prime, and false otherwise.
    >>> is_prime(6)
    False
    >>> is_prime(101)
    True
    >>> is_prime(11)
    True
    >>> is_prime(13441)
    True
    >>> is_prime(61)
    True
    >>> is_prime(4)
    False
    >>> is_prime(1)
    False
    """
    if n == 1:
        return False
    for i in range(2, n):
        if n % i == 0:
            return False
    return True


```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#8` input `[-30]` → solution `True` · plurality `False`
  - `#11` input `[0]` → solution `True` · plurality `False`
  - `#15` input `[-2]` → solution `True` · plurality `False`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 10 — G1 · `HumanEval/31` · model `codegen-16b` · d = 0.10 · n_base = 13
- **Inputs where this solution differs from the plurality**: 8, 11, 15
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def is_prime(n):
    """Return true if a given number is prime, and false otherwise.
    >>> is_prime(6)
    False
    >>> is_prime(101)
    True
    >>> is_prime(11)
    True
    >>> is_prime(13441)
    True
    >>> is_prime(61)
    True
    >>> is_prime(4)
    False
    >>> is_prime(1)
    False
    """

```

- **Solution** (truncated to 2000 chars):

```python


def is_prime(n):
    """Return true if a given number is prime, and false otherwise.
    >>> is_prime(6)
    False
    >>> is_prime(101)
    True
    >>> is_prime(11)
    True
    >>> is_prime(13441)
    True
    >>> is_prime(61)
    True
    >>> is_prime(4)
    False
    >>> is_prime(1)
    False
    """
    "*** YOUR CODE HERE ***"
    if n == 1:
        return False
    for i in range(2, n):
        if n % i == 0:
            return False
    return True

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#8` input `[-30]` → solution `True` · plurality `False`
  - `#11` input `[0]` → solution `True` · plurality `False`
  - `#15` input `[-2]` → solution `True` · plurality `False`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 11 — G1 · `HumanEval/31` · model `codegen-2b` · d = 0.10 · n_base = 13
- **Inputs where this solution differs from the plurality**: 8, 11, 15
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def is_prime(n):
    """Return true if a given number is prime, and false otherwise.
    >>> is_prime(6)
    False
    >>> is_prime(101)
    True
    >>> is_prime(11)
    True
    >>> is_prime(13441)
    True
    >>> is_prime(61)
    True
    >>> is_prime(4)
    False
    >>> is_prime(1)
    False
    """

```

- **Solution** (truncated to 2000 chars):

```python


def is_prime(n):
    """Return true if a given number is prime, and false otherwise.
    >>> is_prime(6)
    False
    >>> is_prime(101)
    True
    >>> is_prime(11)
    True
    >>> is_prime(13441)
    True
    >>> is_prime(61)
    True
    >>> is_prime(4)
    False
    >>> is_prime(1)
    False
    """
    if n == 1:
        return False
    elif n == 2:
        return True
    else:
        for i in range(2, n):
            if n % i == 0:
                return False
        return True

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#8` input `[-30]` → solution `True` · plurality `False`
  - `#11` input `[0]` → solution `True` · plurality `False`
  - `#15` input `[-2]` → solution `True` · plurality `False`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 12 — G1 · `HumanEval/31` · model `codet5p-2b` · d = 0.10 · n_base = 13
- **Inputs where this solution differs from the plurality**: 8, 11, 15
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def is_prime(n):
    """Return true if a given number is prime, and false otherwise.
    >>> is_prime(6)
    False
    >>> is_prime(101)
    True
    >>> is_prime(11)
    True
    >>> is_prime(13441)
    True
    >>> is_prime(61)
    True
    >>> is_prime(4)
    False
    >>> is_prime(1)
    False
    """

```

- **Solution** (truncated to 2000 chars):

```python


def is_prime(n):
    """Return true if a given number is prime, and false otherwise.
    >>> is_prime(6)
    False
    >>> is_prime(101)
    True
    >>> is_prime(11)
    True
    >>> is_prime(13441)
    True
    >>> is_prime(61)
    True
    >>> is_prime(4)
    False
    >>> is_prime(1)
    False
    """

    if n == 1:
        return False
    elif n == 2:
        return True
    else:
        for i in range(2, n):
            if n % i == 0:
                return False
        return True

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#8` input `[-30]` → solution `True` · plurality `False`
  - `#11` input `[0]` → solution `True` · plurality `False`
  - `#15` input `[-2]` → solution `True` · plurality `False`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`


**G1 — `d` high**: 12 case(s), d in [0.10, 1.00].

---

## G2 — `d` middle (`0 < d`)

### Case 13 — G2 · `HumanEval/124` · model `codegen-16b` · d = 0.03 · n_base = 16
- **Inputs where this solution differs from the plurality**: 7
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python

def valid_date(date):
    """You have to write a function which validates a given date string and
    returns True if the date is valid otherwise False.
    The date is valid if all of the following rules are satisfied:
    1. The date string is not empty.
    2. The number of days is not less than 1 or higher than 31 days for months 1,3,5,7,8,10,12. And the number of days is not less than 1 or higher than 30 days for months 4,6,9,11. And, the number of days is not less than 1 or higher than 29 for the month 2.
    3. The months should not be less than 1 or higher than 12.
    4. The date should be in the format: mm-dd-yyyy

    for example: 
    valid_date('03-11-2000') => True

    valid_date('15-01-2012') => False

    valid_date('04-0-2040') => False

    valid_date('06-04-2020') => True

    valid_date('06/04/2020') => False
    """

```

- **Solution** (truncated to 2000 chars):

```python

def valid_date(date):
    """You have to write a function which validates a given date string and
    returns True if the date is valid otherwise False.
    The date is valid if all of the following rules are satisfied:
    1. The date string is not empty.
    2. The number of days is not less than 1 or higher than 31 days for months 1,3,5,7,8,10,12. And the number of days is not less than 1 or higher than 30 days for months 4,6,9,11. And, the number of days is not less than 1 or higher than 29 for the month 2.
    3. The months should not be less than 1 or higher than 12.
    4. The date should be in the format: mm-dd-yyyy

    for example: 
    valid_date('03-11-2000') => True

    valid_date('15-01-2012') => False

    valid_date('04-0-2040') => False

    valid_date('06-04-2020') => True

    valid_date('06/04/2020') => False
    """
    if not date:
        return False
    
    date_list = date.split('-')
    if len(date_list) != 3:
        return False
    
    month, day, year = date_list
    if not month.isdigit() or not day.isdigit() or not year.isdigit():
        return False
    
    month = int(month)
    day = int(day)
    year = int(year)
    
    if month < 1 or month > 12:
        return False
    
    if month in [1, 3, 5, 7, 8, 10, 12]:
        if day < 1 or day > 31:
            return False
    elif month in [4, 6, 9, 11]:
        if day < 1 or day > 30:
            return False
    elif month == 2:
        if day < 1 or day > 29:
            return False
    else:
        return False
    
    return True

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#7` input `['06-04-20202030412']` → solution `True` · plurality `False`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 14 — G2 · `HumanEval/114` · model `codet5p-16b` · d = 0.03 · n_base = 12
- **Inputs where this solution differs from the plurality**: 8
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python

def minSubArraySum(nums):
    """
    Given an array of integers nums, find the minimum sum of any non-empty sub-array
    of nums.
    Example
    minSubArraySum([2, 3, 4, 1, 2, 4]) == 1
    minSubArraySum([-1, -2, -3]) == -6
    """

```

- **Solution** (truncated to 2000 chars):

```python
import math

def minSubArraySum(nums):
    """
    Given an array of integers nums, find the minimum sum of any non-empty sub-array
    of nums.
    Example
    minSubArraySum([2, 3, 4, 1, 2, 4]) == 1
    minSubArraySum([-1, -2, -3]) == -6
    """

    if len(nums) == 0:
        return 0
    if len(nums) == 1:
        return nums[0]
    if len(nums) == 2:
        return min(nums[0], nums[1])
    min_sum = math.inf
    for i in range(len(nums)):
        for j in range(i, len(nums)):
            if sum(nums[i:j+1]) < min_sum:
                min_sum = sum(nums[i:j+1])
    return min_sum

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#8` input `[[-10, -10]]` → solution `-10` · plurality `-20`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 15 — G2 · `HumanEval/22` · model `codet5p-2b` · d = 0.07 · n_base = 3
- **Inputs where this solution differs from the plurality**: 28, 29
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python
from typing import List, Any


def filter_integers(values: List[Any]) -> List[int]:
    """ Filter given list of any python values only for integers
    >>> filter_integers(['a', 3.14, 5])
    [5]
    >>> filter_integers([1, 2, 3, 'abc', {}, []])
    [1, 2, 3]
    """

```

- **Solution** (truncated to 2000 chars):

```python
from typing import List, Any


def filter_integers(values: List[Any]) -> List[int]:
    """ Filter given list of any python values only for integers
    >>> filter_integers(['a', 3.14, 5])
    [5]
    >>> filter_integers([1, 2, 3, 'abc', {}, []])
    [1, 2, 3]
    """

    return [int(value) for value in values if isinstance(value, int)]

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#28` input `[[False, 2, 3]]` → solution `[0,2,3]` · plurality `[False,2,3]`
  - `#29` input `[[False, 2]]` → solution `[0,2]` · plurality `[False,2]`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 16 — G2 · `HumanEval/13` · model `codet5p-2b` · d = 0.03 · n_base = 4
- **Inputs where this solution differs from the plurality**: 18
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def greatest_common_divisor(a: int, b: int) -> int:
    """ Return a greatest common divisor of two integers a and b
    >>> greatest_common_divisor(3, 5)
    1
    >>> greatest_common_divisor(25, 15)
    5
    """

```

- **Solution** (truncated to 2000 chars):

```python


def greatest_common_divisor(a: int, b: int) -> int:
    """ Return a greatest common divisor of two integers a and b
    >>> greatest_common_divisor(3, 5)
    1
    >>> greatest_common_divisor(25, 15)
    5
    """

    if a == 0 or b == 0:
        return 0
    if a == b:
        return a
    if a > b:
        return greatest_common_divisor(a-b, b)
    return greatest_common_divisor(a, b-a)

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#18` input `[144, 143]` → solution `EXC:SystemError` · plurality `1`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 17 — G2 · `HumanEval/55` · model `codet5p-16b` · d = 0.07 · n_base = 5
- **Inputs where this solution differs from the plurality**: 6, 7
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def fib(n: int):
    """Return n-th Fibonacci number.
    >>> fib(10)
    55
    >>> fib(1)
    1
    >>> fib(8)
    21
    """

```

- **Solution** (truncated to 2000 chars):

```python


def fib(n: int):
    """Return n-th Fibonacci number.
    >>> fib(10)
    55
    >>> fib(1)
    1
    >>> fib(8)
    21
    """

    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)


```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#6` input `[True]` → solution `True` · plurality `1`
  - `#7` input `[False]` → solution `False` · plurality `0`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 18 — G2 · `HumanEval/124` · model `starcoder` · d = 0.03 · n_base = 16
- **Inputs where this solution differs from the plurality**: 7
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python

def valid_date(date):
    """You have to write a function which validates a given date string and
    returns True if the date is valid otherwise False.
    The date is valid if all of the following rules are satisfied:
    1. The date string is not empty.
    2. The number of days is not less than 1 or higher than 31 days for months 1,3,5,7,8,10,12. And the number of days is not less than 1 or higher than 30 days for months 4,6,9,11. And, the number of days is not less than 1 or higher than 29 for the month 2.
    3. The months should not be less than 1 or higher than 12.
    4. The date should be in the format: mm-dd-yyyy

    for example: 
    valid_date('03-11-2000') => True

    valid_date('15-01-2012') => False

    valid_date('04-0-2040') => False

    valid_date('06-04-2020') => True

    valid_date('06/04/2020') => False
    """

```

- **Solution** (truncated to 2000 chars):

```python

def valid_date(date):
    """You have to write a function which validates a given date string and
    returns True if the date is valid otherwise False.
    The date is valid if all of the following rules are satisfied:
    1. The date string is not empty.
    2. The number of days is not less than 1 or higher than 31 days for months 1,3,5,7,8,10,12. And the number of days is not less than 1 or higher than 30 days for months 4,6,9,11. And, the number of days is not less than 1 or higher than 29 for the month 2.
    3. The months should not be less than 1 or higher than 12.
    4. The date should be in the format: mm-dd-yyyy

    for example: 
    valid_date('03-11-2000') => True

    valid_date('15-01-2012') => False

    valid_date('04-0-2040') => False

    valid_date('06-04-2020') => True

    valid_date('06/04/2020') => False
    """
    if date == '':
        return False
    else:
        date_list = date.split('-')
        if len(date_list)!= 3:
            return False
        else:
            month = int(date_list[0])
            day = int(date_list[1])
            year = int(date_list[2])
            if month < 1 or month > 12:
                return False
            elif month == 1 or month == 3 or month == 5 or month == 7 or month == 8 or month == 10 or month == 12:
                if day < 1 or day > 31:
                    return False
            elif month == 4 or month == 6 or month == 9 or month == 11:
                if day < 1 or day > 30:
                    return False
            elif month == 2:
                if year % 4 == 0 and year % 100!= 0:
                    if day < 1 or day > 29:
                        return False
                elif year % 400 == 0:
                    if day < 1 or day > 29:
                        return False
                else:
                    if day < 1 or day > 28:
                        return False
            return True

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#7` input `['06-04-20202030412']` → solution `True` · plurality `False`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 19 — G2 · `HumanEval/13` · model `codet5p-6b` · d = 0.03 · n_base = 4
- **Inputs where this solution differs from the plurality**: 18
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def greatest_common_divisor(a: int, b: int) -> int:
    """ Return a greatest common divisor of two integers a and b
    >>> greatest_common_divisor(3, 5)
    1
    >>> greatest_common_divisor(25, 15)
    5
    """

```

- **Solution** (truncated to 2000 chars):

```python


def greatest_common_divisor(a: int, b: int) -> int:
    """ Return a greatest common divisor of two integers a and b
    >>> greatest_common_divisor(3, 5)
    1
    >>> greatest_common_divisor(25, 15)
    5
    """

    if a == 0:
        return b
    if b == 0:
        return a
    if a == b:
        return a
    if a > b:
        return greatest_common_divisor(a - b, b)
    return greatest_common_divisor(a, b - a)


```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - `#18` input `[144, 143]` → solution `EXC:SystemError` · plurality `1`

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`


**G2 — `d` middle (`0 < d`)**: 7 case(s), d in [0.03, 0.07].

---

## G3 — `d = 0` (control)

### Case 20 — G3 · `HumanEval/32` · model `gpt-4-1106-preview` · d = 0.00 · n_base = 100
- **Inputs where this solution differs from the plurality**: none (`d = 0`)
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python
import math


def poly(xs: list, x: float):
    """
    Evaluates polynomial with coefficients xs at point x.
    return xs[0] + xs[1] * x + xs[1] * x^2 + .... xs[n] * x^n
    """
    return sum([coeff * math.pow(x, i) for i, coeff in enumerate(xs)])


def find_zero(xs: list):
    """ xs are coefficients of a polynomial.
    find_zero find x such that poly(x) = 0.
    find_zero returns only only zero point, even if there are many.
    Moreover, find_zero only takes list xs having even number of coefficients
    and largest non zero coefficient as it guarantees
    a solution.
    >>> round(find_zero([1, 2]), 2) # f(x) = 1 + 2x
    -0.5
    >>> round(find_zero([-6, 11, -6, 1]), 2) # (x - 1) * (x - 2) * (x - 3) = -6 + 11x - 6x^2 + x^3
    1.0
    """

```

- **Solution** (truncated to 2000 chars):

```python
import math


def poly(xs: list, x: float) -> float:
    """
    Evaluates polynomial with coefficients xs at point x.
    return xs[0] + xs[1] * x + xs[1] * x^2 + .... xs[n] * x^n
    """
    return sum([coeff * math.pow(x, i) for i, coeff in enumerate(xs)])


def find_zero(xs: list) -> float:
    """ xs are coefficients of a polynomial.
    find_zero find x such that poly(x) = 0.
    find_zero returns only only zero point, even if there are many.
    Moreover, find_zero only takes list xs having even number of coefficients
    and largest non zero coefficient as it guarantees
    a solution.
    >>> round(find_zero([1, 2]), 2) # f(x) = 1 + 2x
    -0.5
    >>> round(find_zero([-6, 11, -6, 1]), 2) # (x - 1) * (x - 2) * (x - 3) = -6 + 11x - 6x^2 + x^3
    1.0
    """
    if len(xs) % 2 != 0 or xs[-1] == 0:
        raise ValueError('List of coefficients must have an even number of terms and the last coefficient must be non-zero.')

    def f(x):
        return poly(xs, x)

    # Use a numerical method to find a zero of the polynomial.
    # Here, we use the Newton-Raphson method.
    x0 = 0  # Initial guess
    tolerance = 1e-7
    max_iterations = 1000
    for _ in range(max_iterations):
        fx = f(x0)
        if abs(fx) < tolerance:
            return x0
        f_prime_x = sum([(i * coeff) * math.pow(x0, i - 1) for i, coeff in enumerate(xs) if i > 0])
        if f_prime_x == 0:
            raise ValueError('Derivative is zero. No solution found.')
        x0 = x0 - fx / f_prime_x
    raise ValueError('No solution found within the maximum number of iterations.')

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - none (solution matches the plurality on every input)

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 21 — G3 · `HumanEval/44` · model `code-llama-34b` · d = 0.00 · n_base = 12
- **Inputs where this solution differs from the plurality**: none (`d = 0`)
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def change_base(x: int, base: int):
    """Change numerical base of input number x to base.
    return string representation after the conversion.
    base numbers are less than 10.
    >>> change_base(8, 3)
    '22'
    >>> change_base(8, 2)
    '1000'
    >>> change_base(7, 2)
    '111'
    """

```

- **Solution** (truncated to 2000 chars):

```python


def change_base(x: int, base: int):
    """Change numerical base of input number x to base.
    return string representation after the conversion.
    base numbers are less than 10.
    >>> change_base(8, 3)
    '22'
    >>> change_base(8, 2)
    '1000'
    >>> change_base(7, 2)
    '111'
    """
    new_number = []
    while x > 0:
        new_number.append(str(x % base))
        x = x // base
    return "".join(reversed(new_number))


```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - none (solution matches the plurality on every input)

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 22 — G3 · `HumanEval/46` · model `starcoder` · d = 0.00 · n_base = 4
- **Inputs where this solution differs from the plurality**: none (`d = 0`)
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def fib4(n: int):
    """The Fib4 number sequence is a sequence similar to the Fibbonacci sequnece that's defined as follows:
    fib4(0) -> 0
    fib4(1) -> 0
    fib4(2) -> 2
    fib4(3) -> 0
    fib4(n) -> fib4(n-1) + fib4(n-2) + fib4(n-3) + fib4(n-4).
    Please write a function to efficiently compute the n-th element of the fib4 number sequence.  Do not use recursion.
    >>> fib4(5)
    4
    >>> fib4(6)
    8
    >>> fib4(7)
    14
    """

```

- **Solution** (truncated to 2000 chars):

```python


def fib4(n: int):
    """The Fib4 number sequence is a sequence similar to the Fibbonacci sequnece that's defined as follows:
    fib4(0) -> 0
    fib4(1) -> 0
    fib4(2) -> 2
    fib4(3) -> 0
    fib4(n) -> fib4(n-1) + fib4(n-2) + fib4(n-3) + fib4(n-4).
    Please write a function to efficiently compute the n-th element of the fib4 number sequence.  Do not use recursion.
    >>> fib4(5)
    4
    >>> fib4(6)
    8
    >>> fib4(7)
    14
    """
    if n == 0:
        return 0
    elif n == 1:
        return 0
    elif n == 2:
        return 2
    elif n == 3:
        return 0
    else:
        return fib4(n-1) + fib4(n-2) + fib4(n-3) + fib4(n-4)

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - none (solution matches the plurality on every input)

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 23 — G3 · `HumanEval/22` · model `codegen-16b` · d = 0.00 · n_base = 3
- **Inputs where this solution differs from the plurality**: none (`d = 0`)
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python
from typing import List, Any


def filter_integers(values: List[Any]) -> List[int]:
    """ Filter given list of any python values only for integers
    >>> filter_integers(['a', 3.14, 5])
    [5]
    >>> filter_integers([1, 2, 3, 'abc', {}, []])
    [1, 2, 3]
    """

```

- **Solution** (truncated to 2000 chars):

```python
from typing import List, Any


def filter_integers(values: List[Any]) -> List[int]:
    """ Filter given list of any python values only for integers
    >>> filter_integers(['a', 3.14, 5])
    [5]
    >>> filter_integers([1, 2, 3, 'abc', {}, []])
    [1, 2, 3]
    """
    return [value for value in values if isinstance(value, int)]


```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - none (solution matches the plurality on every input)

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 24 — G3 · `HumanEval/22` · model `codegen-2b` · d = 0.00 · n_base = 3
- **Inputs where this solution differs from the plurality**: none (`d = 0`)
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python
from typing import List, Any


def filter_integers(values: List[Any]) -> List[int]:
    """ Filter given list of any python values only for integers
    >>> filter_integers(['a', 3.14, 5])
    [5]
    >>> filter_integers([1, 2, 3, 'abc', {}, []])
    [1, 2, 3]
    """

```

- **Solution** (truncated to 2000 chars):

```python
from typing import List, Any


def filter_integers(values: List[Any]) -> List[int]:
    """ Filter given list of any python values only for integers
    >>> filter_integers(['a', 3.14, 5])
    [5]
    >>> filter_integers([1, 2, 3, 'abc', {}, []])
    [1, 2, 3]
    """
    return list(filter(lambda x: isinstance(x, int), values))


```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - none (solution matches the plurality on every input)

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`

### Case 25 — G3 · `HumanEval/63` · model `starcoder` · d = 0.00 · n_base = 7
- **Inputs where this solution differs from the plurality**: none (`d = 0`)
- **Docstring / prompt** (verbatim, truncated to 2000 chars):

```python


def fibfib(n: int):
    """The FibFib number sequence is a sequence similar to the Fibbonacci sequnece that's defined as follows:
    fibfib(0) == 0
    fibfib(1) == 0
    fibfib(2) == 1
    fibfib(n) == fibfib(n-1) + fibfib(n-2) + fibfib(n-3).
    Please write a function to efficiently compute the n-th element of the fibfib number sequence.
    >>> fibfib(1)
    0
    >>> fibfib(5)
    4
    >>> fibfib(8)
    24
    """

```

- **Solution** (truncated to 2000 chars):

```python


def fibfib(n: int):
    """The FibFib number sequence is a sequence similar to the Fibbonacci sequnece that's defined as follows:
    fibfib(0) == 0
    fibfib(1) == 0
    fibfib(2) == 1
    fibfib(n) == fibfib(n-1) + fibfib(n-2) + fibfib(n-3).
    Please write a function to efficiently compute the n-th element of the fibfib number sequence.
    >>> fibfib(1)
    0
    >>> fibfib(5)
    4
    >>> fibfib(8)
    24
    """
    if n == 0:
        return 0
    elif n == 1:
        return 0
    elif n == 2:
        return 1
    else:
        return fibfib(n-1) + fibfib(n-2) + fibfib(n-3)

```

- **Differences** (max 3; index, mutation input, solution output, plurality output):
  - none (solution matches the plurality on every input)

- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`


**G3 — `d = 0` (control)**: 6 case(s), d in [0.00, 0.00].

---

## Tally (fill after reading, rubric §2 codes)

| | A | B | C | D | E | F |
|---|---|---|---|---|---|---|
| G1 |  |  |  |  |  |  |
| G2 |  |  |  |  |  |  |
| G3 |  |  |  |  |  |  |

`κ` (Cohen, after both annotators are done): `___`
