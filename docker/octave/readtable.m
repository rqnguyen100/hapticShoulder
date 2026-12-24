function t = readtable (file)
  % Reads the CSV files of matlab/ as MATLAB's readtable does: the last text
  % line before the numbers is the header; clock times become seconds.
  lines = strsplit (strrep (fileread (file), "\r", ""), "\n");
  lines = lines(! cellfun (@isempty, strtrim (lines)));
  header = 0;
  do
    header++;
  until (! isempty (regexp (lines{header+1}, '^\s*(-?[\d.]+|0x\w+)\s*,')))
  names = cellfun (@matlab_name, strtrim (strsplit (lines{header}, ",")), "UniformOutput", false);
  names = names(! cellfun (@isempty, names));
  n = numel (names);
  rows = lines(header+1:end);
  data = NaN (numel (rows), n);
  for i = 1:numel (rows)
    cells = strtrim (strsplit (rows{i}, ",", "CollapseDelimiters", false));
    for j = 1:min (n, numel (cells))
      c = cells{j};
      if (any (c == ":"))
        data(i,j) = [3600 60 1] * sscanf (c, "%f:%f:%f");
      elseif (! strncmp (c, "0x", 2))
        data(i,j) = str2double (c);
      end
    end
  end
  t = compat_table (names, num2cell (data, 1));
end

function name = matlab_name (name)
  % MATLAB's rule: drop blanks and capitalise the next letter, then "_".
  [tok, pos] = regexp (name, '\s+(\w)', "tokens", "tokenExtents");
  for k = 1:numel (tok)
    name(pos{k}(1)) = toupper (tok{k}{1});
  end
  name = regexprep (regexprep (name, '\s', ""), '\W', "_");
end
