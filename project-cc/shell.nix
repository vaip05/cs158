{pkgs?import <nixpkgs> {}}:pkgs.mkShell {
  buildInputs=[(pkgs.python3.withPackages (ps: [ps.mininet-python ps.distutils ps.matplotlib]))];
}
