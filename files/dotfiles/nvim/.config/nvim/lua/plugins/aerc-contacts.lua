return {
  "saghen/blink.cmp",
  opts = {
    sources = {
      per_filetype = {
        mail = { inherit_defaults = true, "aerc_contacts" },
      },
      providers = {
        aerc_contacts = {
          name = "Contacts",
          module = "config.aerc_contacts",
          enabled = function()
            return vim.env.AERC_ACCOUNT ~= nil
          end,
          score_offset = 10,
        },
      },
    },
  },
}
