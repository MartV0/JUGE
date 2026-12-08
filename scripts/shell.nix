let
  nixpkgs = fetchTarball "https://github.com/NixOS/nixpkgs/tarball/fe13242281a67641c0102cdb1087f0ebe586c7df";
  pkgs = import nixpkgs {
    config = { };
    overlays = [ ];
  };
in
pkgs.mkShell {
  packages = [
    (pkgs.python3.withPackages (
      python-pkgs: with python-pkgs; [
        numpy
        matplotlib
        pandas
        scipy
        scikit-posthocs
        adjusttext
        seaborn
      ]
    ))
  ];
}
