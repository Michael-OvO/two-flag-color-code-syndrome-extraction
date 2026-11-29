//
// Created by Balint Pato on 1/28/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#include "config.h"
#include "fmt/core.h"
#include <filesystem>

fs::path codez::resolveConfigFilePath(const std::string configfilename) {
  fs::path conf("conf");
  if (!is_directory(conf)) {
    conf = fs::path("../conf");
  }
  if (char *confFolder = getenv("STEANE_CONF")) {
    conf = fs::path(confFolder);
  }
  if (!is_directory(conf)) {
    throw std::invalid_argument(fmt::format(
        "Can't find configuration folder '{}'", absolute(conf).string()));
  }

  auto configFilePath = conf / configfilename;
  if (!fs::is_regular_file(configFilePath)) {
    throw std::invalid_argument(fmt::format("Can't find configuration file {}",
                                            configFilePath.string()));
  }
  return configFilePath;
}