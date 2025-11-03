{
  description = "Winnow - Fast Linux photo viewer for culling JPEG photos";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs = { self, nixpkgs, flake-utils }:
    flake-utils.lib.eachDefaultSystem (system:
      let
        pkgs = nixpkgs.legacyPackages.${system};

        # System dependencies for PySide6 and image processing
        systemDeps = with pkgs; [
          # Qt6 libraries for PySide6
          qt6.qtbase
          qt6.qtdeclarative
          libGL

          # C++ standard library (required by PySide6)
          stdenv.cc.cc.lib

          # Image format support
          libjpeg_turbo

          # X11 and GUI libraries for Linux
          xorg.libX11
          xorg.libxcb
          libxkbcommon
          fontconfig
          freetype
          dbus
          glib
          zstd

          # Additional compression libraries
          zlib
          bzip2
        ];

        # Development tools
        devTools = with pkgs; [
          uv                    # Python package manager
          python311             # Python interpreter
          ruff                  # Linter and formatter
          git                   # Version control
        ];

      in {
        # Development shell
        devShells.default = pkgs.mkShell {
          buildInputs = systemDeps ++ devTools;

          # Environment variables for Qt
          shellHook = ''
            export QT_QPA_PLATFORM_PLUGIN_PATH="${pkgs.qt6.qtbase}/lib/qt-6/plugins"
            export QT_PLUGIN_PATH="${pkgs.qt6.qtbase}/lib/qt-6/plugins"

            # Set up uv virtual environment if not already done
            if [ ! -d .venv ]; then
              echo "Creating Python virtual environment with uv..."
              uv venv
              echo "Installing dependencies..."
              uv sync
            fi

            echo "Winnow development environment loaded"
          '';

          # Make system libraries findable
          LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath systemDeps;
        };
      }
    );
}
