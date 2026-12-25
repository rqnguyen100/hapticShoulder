function out = subsref (t, s)
  if (! strcmp (s(1).type, "()") || numel (s(1).subs) != 2)
    error ("compat_table: only t(rows, \"Name\") is supported");
  end
  k = find (strcmp (t.names, s(1).subs{2}));
  if (numel (k) != 1)
    error ("compat_table: no column '%s'", s(1).subs{2});
  end
  out = compat_table (t.names(k), {t.columns{k}(s(1).subs{1}, :)});
end
