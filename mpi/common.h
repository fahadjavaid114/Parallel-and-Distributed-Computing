#ifndef PDC_MPI_COMMON_H
#define PDC_MPI_COMMON_H

#include <mpi.h>
#include <stdio.h>
#include <stdlib.h>

static inline void mpi_fail(const char *message)
{
    fprintf(stderr, "%s\n", message);
    fflush(stderr);
    /* Abort the whole job so peers cannot remain blocked. */
    MPI_Abort(MPI_COMM_WORLD, EXIT_FAILURE);
    exit(EXIT_FAILURE);
}

static inline void mpi_check(int result, const char *operation)
{
    if (result != MPI_SUCCESS) {
        char message[MPI_MAX_ERROR_STRING];
        int length = 0;
        /* Convert the MPI error code into a readable diagnostic. */
        if (MPI_Error_string(result, message, &length) == MPI_SUCCESS)
            fprintf(stderr, "%s: %.*s\n", operation, length, message);
        mpi_fail(operation);
    }
}

#define MPI_CHECK(call) mpi_check((call), #call)

static inline void mpi_start(int *argc, char ***argv, int *rank, int *size)
{
    /* Start MPI before using any communicator or running MPI error handling. */
    if (MPI_Init(argc, argv) != MPI_SUCCESS) {
        fprintf(stderr, "MPI_Init failed\n");
        exit(EXIT_FAILURE);
    }
    /* Return errors to our checker so it can print the failing operation. */
    MPI_CHECK(MPI_Comm_set_errhandler(MPI_COMM_WORLD, MPI_ERRORS_RETURN));
    /* Identify this rank in the world communicator. */
    MPI_CHECK(MPI_Comm_rank(MPI_COMM_WORLD, rank));
    /* Get the number of ranks in this job. */
    MPI_CHECK(MPI_Comm_size(MPI_COMM_WORLD, size));
}

static inline int mpi_finish(int status)
{
    /* Release MPI resources after all communication has completed. */
    if (MPI_Finalize() != MPI_SUCCESS) {
        fprintf(stderr, "MPI_Finalize failed\n");
        return EXIT_FAILURE;
    }
    return status;
}

#endif

