return {
  {
    "3rd/image.nvim",
    ft = { "markdown", "markdown.mdx" },
    opts = {
      -- Alacritty has no image protocol; ueberzug++ overlays images on Wayland.
      backend = "ueberzug",
      processor = "magick_cli",
      integrations = {
        markdown = {
          enabled = false,
        },
      },
      max_width_window_percentage = 80,
      max_height_window_percentage = 80,
    },
  },
  {
    "3rd/diagram.nvim",
    ft = { "markdown", "markdown.mdx" },
    dependencies = { "3rd/image.nvim" },
    opts = function()
      return {
        events = {
          render_buffer = { "BufWinEnter", "InsertLeave" },
          clear_buffer = { "BufLeave" },
        },
        integrations = {
          require("diagram.integrations.markdown"),
        },
        renderer_options = {
          mermaid = {
            theme = "dark",
            background = "transparent",
            scale = 2,
          },
        },
      }
    end,
    keys = {
      {
        "<leader>md",
        function()
          require("diagram").show_diagram_hover()
        end,
        ft = { "markdown", "markdown.mdx" },
        desc = "Show diagram at cursor",
      },
    },
  },
}
