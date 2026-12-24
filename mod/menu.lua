-- Native menu adapter. Button identifiers come from the active menu's own layout.
-- Action names are fixed. Never forward user strings to the UI or to an engine loop.
local pages = {
  main = {start="start", continue="continue"},
  start_new = {slot_change="slots", ["return"]="back"},
  slots_playlevels = {["1"]="slotone", ["2"]="slottwo", ["3"]="slotthree", ["return"]="back"},
  watchintro = {yes="intro", no="skip", cancel="back"},
  pause = {resume="resume", ["return"]="map", returnmain="main"},
}
local function continuation()
  local world = MF_read("settings","savegame","world")
  local index = tonumber(MF_read("settings","savegame","slot"))
  if world == "baba" and index and index >= 0 and index <= 2 then return index+1 end
end

-- If a first clear was saved but the map transition was interrupted, 483 can
-- load the correct start map with an empty navigation stack. Do not change
-- the selected level, unlock status, or any file. Rebuild only that live root.
local function ensure_root()
  if #leveltree > 0 then return "present" end
  local g = generaldata.strings
  local root = MF_read("world","general","start")
  local first = MF_read("world","general","firstlevel")
  if tostring(MF_getversion()) ~= "483" or g[WORLD] ~= "baba" or g[WORLD] ~= g[BASEWORLD]
     or root == "" or first == "" or root ~= g[CURRLEVEL] or #leveltree_id ~= 0
     or tonumber(MF_read("save",g[WORLD],first)) ~= 3
     or MF_read("save",g[WORLD],"leveltree") ~= "" then return "not_applicable" end
  local label = g[LEVELNUMBER_NAME]
  local mapid = getlevelid(0,0,root)
  if not mapid or mapid == "" or MF_read("level","general","mapid") ~= "map" then
    return "not_applicable"
  end
  rebuildleveltree({root},{mapid})
  g[LEVELNUMBER_NAME] = label
  return "restored"
end

-- One-shot guard for the native loader. It only wraps a launch made by this
-- adapter and is detached when the loader collapses the stack or starts play.
local function guard_loader()
  if baba_mcp_release_guard then baba_mcp_release_guard() end
  local original = collapseleveltree
  local guarded, release
  release = function()
    if collapseleveltree == guarded then collapseleveltree = original end
    baba_mcp_release_guard = nil
    for i,fn in ipairs(mod_hook_functions.level_start) do
      if fn == release then table.remove(mod_hook_functions.level_start,i); break end
    end
  end
  guarded = function(...)
    release()
    if #leveltree == 0 then ensure_root() end
    return original(...)
  end
  baba_mcp_release_guard = release
  collapseleveltree = guarded
  table.insert(mod_hook_functions.level_start,release)
end
local function button(page, id)
  local expected = menufuncs[page].button
  for _,fixed in ipairs(MF_getbutton(id)) do
    local b = mmf.newObject(fixed)
    if b.strings[BUTTONID] == expected and b.strings[BUTTONFUNC] == id and b.visible then
      return b
    end
  end
end

local function layout()
  local page = editor.strings[MENU]
  local def = menufuncs[page]
  local structures = def and def.structure or {}
  local rows = structures[generaldata.strings[BUILD]] or structures[1] or {}
  local entries = {}
  if pages[page] then
    for y,line in ipairs(rows) do
      for x,cell in ipairs(line) do
        local id = cell[1]
        local act = pages[page][id]
        if act == "continue" and not continuation() then act = nil end
        if page == "start_new" and id:match("^%d+,baba$") then act = "baba" end
        local b = button(page,id)
        local enabled = b and b.values[BUTTON_DISABLED] == 0
        entries[#entries+1] = {id=id,x=x-1,y=y-1,enabled=enabled,action=act,b=b}
      end
    end
  end
  return page, rows, entries
end

local function read(row)
  local page, rows, entries = layout()
  local x, y = editor2.values[MENU_XPOS], editor2.values[MENU_YPOS]
  local selected = editor2.strings[MENUOPTION]
  local settled = generaldata.values[INEDITOR] == 0 and math.abs(editor2.values[MENU_XOFFSET]) < 1 and
                  math.abs(editor2.values[MENU_YOFFSET]) < 1
  row("M",x,y,selected,menu[2],generaldata2.values[INMENU],settled and 1 or 0)
  for _,it in ipairs(entries) do
    row("I",it.id,it.x,it.y,it.enabled and 1 or 0,it.action)
  end
  row("P",MF_getversion(),menu[1],page=="main" and continuation() or nil)
end

local function select_item(it,rows)
  editor2.values[MENU_XPOS] = it.x
  editor2.values[MENU_YPOS] = it.y
  editor2.values[MENU_XDIM] = #rows[it.y+1]
  editor2.values[MENU_YDIM] = #rows
  editor2.strings[MENUOPTION] = it.id
end

local dirs = {up={0,-1},down={0,1},left={-1,0},right={1,0}}
local function act(action)
  if action == "pause" and editor.strings[MENU] == "ingame" and menu[1] == "ingame" then
    if tostring(MF_getversion()) ~= "483" or generaldata.values[IGNORE] ~= 0 or
       generaldata.values[UPDATE] ~= 0 or generaldata2.values[INPAUSEMENU] ~= 0 or
       generaldata2.values[ENDINGGOING] ~= 0 or generaldata5.values[AUTO_ON] ~= 0 then return "busy" end
    submenu("pause")
    editor2.values[MENU_XPOS],editor2.values[MENU_YPOS] = 0,0
    generaldata2.values[INPAUSEMENU] = 1
    MF_menubackground(true)
    return "sent"
  end
  if action == "ensuremap" and editor.strings[MENU] == "ingame" and generaldata.values[IGNORE] == 0
     and generaldata2.values[INPAUSEMENU] == 0 and #(unitlists.cursor or {}) > 0 then
    return ensure_root()
  end
  local page, rows, entries = layout()
  if page == "" or menu[1] == "intro" then return "splash" end
  if tostring(MF_getversion()) ~= "483" then return "unsupported_build" end
  if not pages[page] or menu[1] ~= page then return "unsupported_page" end
  if generaldata2.values[INMENU] ~= 1 or math.abs(editor2.values[MENU_XOFFSET]) >= 1 or
     math.abs(editor2.values[MENU_YOFFSET]) >= 1 then return "busy" end
  local x, y = editor2.values[MENU_XPOS], editor2.values[MENU_YPOS]
  local dir = dirs[action]
  local it
  if dir then
    if #rows == 0 then return "empty" end
    for i=1,(dir[1] == 0 and #rows or #(rows[y+1] or {})) do
      local ny = (y + dir[2]*i) % #rows
      local size = #rows[ny+1]
      if size > 0 then
        local nx = dir[1] == 0 and math.min(x,size-1) or (x + dir[1]*i) % size
        for _,entry in ipairs(entries) do
          if entry.x == nx and entry.y == ny and entry.enabled then
            select_item(entry,rows)
            return "sent"
          end
        end
      end
    end
    return "disabled"
  end
  for _,entry in ipairs(entries) do
    if entry.action == action or (action=="confirm" and entry.x == x and entry.y == y and
        entry.id == editor2.strings[MENUOPTION] and entry.action) then
      it = entry
      break
    end
  end
  if not it or not it.action then return "not_allowed" end
  if it.action == "continue" and action ~= "continue" then return "explicit_slot_required" end
  if page == "slots_playlevels" and menu[2] ~= "start_new" then return "unsupported_page" end
  if page == "watchintro" and (menu[2] ~= "start_new" or generaldata.strings[WORLD] ~= "baba") then
    return "unsupported_page"
  end
  if not it.enabled or it.b.values[BUTTON_PRESSED] ~= 0 then return "disabled" end
  select_item(it,rows)
  if it.action == "continue" or it.action == "baba" or it.action == "intro" or it.action == "skip" then
    guard_loader()
  end
  -- Build 483: buttonpress reads the same fixed UI object ID as a native click.
  -- Pass the Lua number directly. Serializing it through a string loses precision.
  generaldata4.values[12] = it.b.fixed
  MF_loop("buttonpress",1)
  return "sent"
end

baba_mcp_menu = {read=read, act=act}
