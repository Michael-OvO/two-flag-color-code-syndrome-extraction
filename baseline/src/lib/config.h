//
// Created by Balint Pato on 1/28/22.
// Copyright (c) 2022 Balint Pato. All rights reserved.
//

#ifndef STEANE_CONFIG_H
#define STEANE_CONFIG_H
#include <filesystem>

namespace fs = std::filesystem;

namespace codez {
fs::path resolveConfigFilePath(const std::string configfilename);
}
#endif // STEANE_CONFIG_H
