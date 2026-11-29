#include "common.h"

enum { N = 1000000 };

int main(int argc, char **argv)
{
    int rank, size;
    mpi_start(&argc, &argv, &rank, &size);
    if (N % size != 0) {
        if (rank == 0)
            fprintf(stderr, "The process count must divide %d.\n", N);
        return mpi_finish(EXIT_FAILURE);
    }

    int count = N / size;
    int *values = NULL;
    int *local = malloc((size_t)count * sizeof(*local));
    if (!local)
        mpi_fail("Cannot allocate local array.");

    if (rank == 0) {
        values = malloc((size_t)N * sizeof(*values));
        if (!values)
            mpi_fail("Cannot allocate root array.");
        for (int i = 0; i < N; ++i)
            values[i] = i + 1;
    }

    /* Align the start of the parallel section after root initialization. */
    MPI_CHECK(MPI_Barrier(MPI_COMM_WORLD));
    /* Read the wall clock immediately before distribution. */
    double started = MPI_Wtime();
    /* Distribute one equal contiguous chunk from root to each rank. */
    MPI_CHECK(MPI_Scatter(values, count, MPI_INT, local, count, MPI_INT, 0, MPI_COMM_WORLD));
    long long subtotal = 0;
    long long total = 0;
    for (int i = 0; i < count; ++i)
        subtotal += local[i];
    /* Combine the 64-bit local sums at root. */
    MPI_CHECK(MPI_Reduce(&subtotal, &total, 1, MPI_LONG_LONG_INT, MPI_SUM, 0, MPI_COMM_WORLD));
    /* Ensure all ranks have finished the measured section. */
    MPI_CHECK(MPI_Barrier(MPI_COMM_WORLD));
    /* Read the end time after all communication and computation. */
    double elapsed = MPI_Wtime() - started;

    int passed = 1;
    if (rank == 0) {
        long long expected = (long long)N * (N + 1) / 2;
        passed = total == expected;
        printf("p=%d sum=%lld expected=%lld %s\nElapsed (seconds): %.9f\n",
               size, total, expected, passed ? "PASS" : "FAIL", elapsed);
    }
    free(local);
    free(values);
    return mpi_finish(passed ? EXIT_SUCCESS : EXIT_FAILURE);
}

