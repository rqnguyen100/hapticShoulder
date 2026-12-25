function t = compat_table (names, columns)
  % Small stand-in for the MATLAB table type: t(:,"Name") selects a column.
  t = class (struct ("names", {names}, "columns", {columns}), "compat_table");
end
