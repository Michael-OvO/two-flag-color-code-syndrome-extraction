//
// Created by Balint Pato on 5/3/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#ifndef STEANE_FILE_H
#define STEANE_FILE_H

#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sys/fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#include <vector>

using namespace std;

inline bool file_exists(const string &name) {
  struct stat buffer;
  return (stat(name.c_str(), &buffer) == 0);
}

/* Open and exclusive-lock file, creating it (-rw-------)
 * if necessary. If fdptr is not NULL, the descriptor is
 * saved there. The descriptor is never one of the standard
 * descriptors STDIN_FILENO, STDOUT_FILENO, or STDERR_FILENO.
 * If successful, the function returns 0.
 * Otherwise, the function returns nonzero errno:
 *     EINVAL: Invalid lock file path
 *     EMFILE: Too many open files
 *     EALREADY: Already locked
 * or one of the open(2)/creat(2) errors.
 */
static int lockfile(const char *const filepath, int *const fdptr) {
  struct flock lock;
  int used = 0; /* Bits 0 to 2: stdin, stdout, stderr */
  int fd;

  /* In case the caller is interested in the descriptor,
   * initialize it to -1 (invalid). */
  if (fdptr)
    *fdptr = -1;

  /* Invalid path? */
  if (filepath == NULL || *filepath == '\0')
    return errno = EINVAL;

  /* Open the file. */
  do {
    fd = open(filepath, O_RDWR | O_CREAT, 0600);
  } while (fd == -1 && errno == EINTR);
  if (fd == -1) {
    if (errno == EALREADY)
      errno = EIO;
    return errno;
  }

  /* Move fd away from the standard descriptors. */
  while (1)
    if (fd == STDIN_FILENO) {
      used |= 1;
      fd = dup(fd);
    } else if (fd == STDOUT_FILENO) {
      used |= 2;
      fd = dup(fd);
    } else if (fd == STDERR_FILENO) {
      used |= 4;
      fd = dup(fd);
    } else
      break;

  /* Close the standard descriptors we temporarily used. */
  if (used & 1)
    close(STDIN_FILENO);
  if (used & 2)
    close(STDOUT_FILENO);
  if (used & 4)
    close(STDERR_FILENO);

  /* Did we run out of descriptors? */
  if (fd == -1)
    return errno = EMFILE;

  /* Exclusive lock, cover the entire file (regardless of size). */
  lock.l_type = F_WRLCK;
  lock.l_whence = SEEK_SET;
  lock.l_start = 0;
  lock.l_len = 0;
  if (fcntl(fd, F_SETLK, &lock) == -1) {
    /* Lock failed. Close file and report locking failure. */
    close(fd);
    return errno = EALREADY;
  }

  /* Save descriptor, if the caller wants it. */
  if (fdptr)
    *fdptr = fd;

  return 0;
}

template <typename T>
void log_to_file(const string &filename, const vector<T> message) {
  while (true) {
    int result;
    result = lockfile(filename.c_str(), NULL);
    if (result == 0) {
      ofstream f;
      f.open(filename, ios::out | ios::app);
      for (const auto &msg : message) {
        f << msg << ";";
      }
      f << "\n";
      f.close();
      return;
    } else if (result == EALREADY) {
      cout << "LOCKED! \n";
    } else {
      cout << "LOCK ERROR  " << strerror(result) << "\n";
    }
  }
}

#endif // STEANE_FILE_H
