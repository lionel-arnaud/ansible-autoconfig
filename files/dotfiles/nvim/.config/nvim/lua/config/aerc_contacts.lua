local Source = {}

function Source.new()
  return setmetatable({}, { __index = Source })
end

function Source:get_completions(context, callback)
  local row, column = unpack(context.cursor)
  local before_cursor = context.line:sub(1, column)
  local header = before_cursor:match("^([%a]+):")
  -- The first blank line separates the message headers from the body.
  if
    not header
    or not vim.tbl_contains({ "to", "cc", "bcc" }, header:lower())
    or vim.tbl_contains(vim.api.nvim_buf_get_lines(context.bufnr, 0, row - 1, false), "")
  then
    callback()
    return
  end

  local start = before_cursor:match("^.*,[ \t]*()") or before_cursor:match("^[%a]+:[ \t]*()")
  local query = vim.fn.tolower(before_cursor:sub(start))
  local items = {}
  local data_home = vim.env.XDG_DATA_HOME
  if not data_home or data_home == "" then
    data_home = vim.fn.expand("~/.local/share")
  end
  local contacts = vim.fn.strchars(query) >= 2 and io.open(data_home .. "/aerc/contacts.tsv", "r")
  if contacts then
    for line in contacts:lines() do
      local address, name = line:match("^([^\t]+)\t(.*)$")
      if address then
        local label = name == "" and address or (name .. " <" .. address .. ">")
        if vim.fn.tolower(label):find(query, 1, true) then
          items[#items + 1] = {
            label = label,
            kind = vim.lsp.protocol.CompletionItemKind.Reference,
            textEdit = {
              newText = address,
              range = {
                start = { line = row - 1, character = start - 1 },
                ["end"] = { line = row - 1, character = column },
              },
            },
          }
        end
      end
    end
    contacts:close()
  end

  callback({ items = items, is_incomplete_forward = true, is_incomplete_backward = true })
end

return Source
