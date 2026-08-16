return {
  {
    "bjarneo/aether.nvim",
    branch = "v3",
    name = "aether",
    priority = 1000,
    opts = {
      colors = {
        bg = "#0a0612",
        dark_bg = "#050208",
        darker_bg = "#020104",
        lighter_bg = "#1a1028",

        fg = "#c8ffd4",
        dark_fg = "#4a7a58",
        light_fg = "#e0ffe8",
        bright_fg = "#f0fff4",
        muted = "#4a3a55",

        red = "#ff4d2a",
        yellow = "#d6ff3a",
        orange = "#ff7a2e",
        green = "#39c96a",
        cyan = "#2de8ff",
        blue = "#5a72c5",
        magenta = "#e84cff",
        brown = "#ECCDBE",

        bright_red = "#ff7a4d",
        bright_yellow = "#ecff6a",
        bright_green = "#39ff14",
        bright_cyan = "#7af0ff",
        bright_blue = "#7c93fd",
        bright_magenta = "#f48cff",

        accent = "#e84cff",
        cursor = "#f0fff4",
        foreground = "#c8ffd4",
        background = "#0a0612",
        selection = "#39c96a",
        selection_foreground = "#f0fff4",
        selection_background = "#39c96a",
      },
    },
  },
  {
    "LazyVim/LazyVim",
    opts = {
      colorscheme = "aether",
    },
  },
}
