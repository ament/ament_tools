# Copyright 2015 Open Source Robotics Foundation, Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import re

from ament_package.dependency import Dependency
from ament_package.export import Export
from ament_package.package import Package

__all__ = ('entry_point_data')


def package_exists_at(path):
    return os.path.exists(os.path.join(path, 'CMakeLists.txt'))


def parse_package(path):
    if not package_exists_at(path):
        return None
    cmakelists = os.path.join(path, 'CMakeLists.txt')
    data = extract_data(cmakelists)
    pkg = Package(filename=cmakelists, **data)
    pkg.exports = [Export('build_type', content='cmake')]
    return pkg


def extract_data(cmakelists):
    with open(cmakelists, 'r') as h:
        content = h.read()
    content = remove_cmake_comments(content)

    data = {}
    data['name'] = extract_project_name(content)
    if not data['name']:
        raise RuntimeError("Failed to extract project name from '%s'" % cmakelists)

    build_depends = extract_build_dependencies(cmakelists, content)
    data['build_depends'] = [Dependency(name) for name in build_depends]

    return data


def remove_cmake_comments(content):
    lines = content.splitlines()
    for index, line in enumerate(lines):
        lines[index] = remove_cmake_comments_from_line(line)
    return '\n'.join(lines)


def remove_cmake_comments_from_line(line):
    # match coments starting with # which are not within a string enclosed in double quotes
    # strings:  vvvvvvvvv
    # comments:           vvvvv
    # other:                    vvvvvvvv
    pattern = r'("[^"]*")|(#.*)|([^#"]*)'

    modline = ''
    for matches in re.findall(pattern, line):
        modline += matches[0] + matches[2]
    return modline


def extract_project_name(content):
    # extract project name
    # keyword:          vvvvvvv
    # optional whitespaces:    vvv  vvv                      vvv
    # parenthesis:                vv                                    vv
    # optional quotes:                 vvvv               vv
    # project name:                        vvvvvvvvvvvvvvv
    # optional languages:                                       vvvvvvvv
    match = re.search(r'project\s*\(\s*("?)([a-zA-Z0-9_]+)\1(\s+[^\)]*)?\)', content)
    if not match:
        return None
    return match.group(2)


def extract_build_dependencies(file_path, content):
    # extract found packages
    # keyword:             vvvvvvvvvvvv
    # optional whitespaces:            vvv  vvv                      vvv
    # parenthesis:                        vv                                    vv
    # optional quotes:                         vvvv               vv
    # package name:                                vvvvvvvvvvvvvvv
    # optional arguments:                                               vvvvvvvv
    matches = re.findall(r'find_package\s*\(\s*("?)([a-zA-Z0-9_]+)\1(\s+[^\)]*)?\)', content)
    deps = [m[1] for m in matches]
    # extract add_subdirectory calls
    # keyword:             vvvvvvvvvvvvvvvv
    # optional whitespaces:                vvv  vvv          vvv
    # parenthesis:                            vv                vv
    # optional quotes:                             vvvv    vv
    # directory name:                                  vvvv
    matches = re.findall(r'add_subdirectory\s*\(\s*("?)(.+)\1\s*\)', content)
    subdirs = [m[1] for m in matches]
    # extract subdirs calls
    # keyword:             vvvvvvv
    # optional whitespaces:       vvv  vvv          vvv
    # parenthesis:                   vv                vv
    # optional quotes:                    vvvv    vv
    # directory name:                         vvvv
    matches = re.findall(r'subdirs\s*\(\s*("?)(.+)\1\s*\)', content)
    subdirs += [m[1] for m in matches]
    for subdir in subdirs:
        next_cmake_lists = os.path.join(os.path.dirname(file_path), subdir, 'CMakeLists.txt')
        if not os.path.isfile(next_cmake_lists):
            continue
        with open(next_cmake_lists, 'r') as h:
            next_content = h.read()
            next_content = remove_cmake_comments(next_content)
        deps.extend(extract_build_dependencies(next_cmake_lists, next_content))
    return deps


# meta information of the entry point
entry_point_data = dict(
    name='cmake',
    description="A package containing a 'CMakeLists.txt' file.",
    package_exists_at=package_exists_at,
    parse_package=parse_package,
    # other package types must be checked before
    # since they might also contain a CMakeLists.txt file
    depends=['ament'],
)
