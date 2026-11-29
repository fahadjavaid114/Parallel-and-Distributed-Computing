#include "common.h"
#include <errno.h>
#include <limits.h>

static int parse_int(const char *text, int *value)
{
    char *end;
    errno = 0;
    long parsed = strtol(text, &end, 10);
    if (text == end || *end || errno == ERANGE || parsed < INT_MIN || parsed > INT_MAX)
        return 0;
    *value = (int)parsed;
    return 1;
}

static int is_prime(long long value)
{
    if (value < 2 || value % 2 == 0)
        return value == 2;
    for (long long divisor = 3; divisor * divisor <= value; divisor += 2)
        if (value % divisor == 0)
            return 0;
    return 1;
}

int main(int argc, char **argv)
{
    int rank, size;
    mpi_start(&argc, &argv, &rank, &size);
    int bounds[2] = {1, 0};  /* A reversed range also signals invalid input. */
    if (rank == 0 && (argc != 3 || !parse_int(argv[1], &bounds[0]) ||
                      !parse_int(argv[2], &bounds[1]) || bounds[0] > bounds[1])) {
        fprintf(stderr, "Usage: q2b_primes a b (integer endpoints with a <= b)\n");
        bounds[0] = 1;
        bounds[1] = 0;
    }

    /* Broadcast both endpoints together in one collective operation. */
    MPI_CHECK(MPI_Bcast(bounds, 2, MPI_INT, 0, MPI_COMM_WORLD));
    if (bounds[0] > bounds[1])
        return mpi_finish(EXIT_FAILURE);

    long long length = (long long)bounds[1] - bounds[0] + 1;
    long long chunk = length / size;
    long long start = (long long)bounds[0] + rank * chunk;
    long long limit = rank == size - 1 ? (long long)bounds[1] + 1 : start + chunk;
    long long count = 0;
    for (long long candidate = start < 2 ? 2 : start; candidate < limit; ++candidate)
        count += is_prime(candidate);

    long long *counts = NULL;
    if (rank == 0) {
        counts = calloc((size_t)size, sizeof(*counts));
        if (!counts)
            mpi_fail("Cannot allocate prime counts.");
    }
    /* Collect one prime count per process in rank order at root. */
    MPI_CHECK(MPI_Gather(&count, 1, MPI_LONG_LONG_INT, counts, 1, MPI_LONG_LONG_INT,
                         0, MPI_COMM_WORLD));
    int passed = 1;
    if (rank == 0) {
        long long total = 0;
        for (int i = 0; i < size; ++i) {
            printf("Process %d: %lld primes\n", i, counts[i]);
            total += counts[i];
        }
        printf("Total primes between %d and %d: %lld\n", bounds[0], bounds[1], total);
        if (bounds[0] == 2 && bounds[1] == 100000) {
            passed = total == 9592;
            printf("Known total verification: %s\n", passed ? "PASS" : "FAIL");
        }
    }
    free(counts);
    return mpi_finish(passed ? EXIT_SUCCESS : EXIT_FAILURE);
}

