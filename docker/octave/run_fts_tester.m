% Runs matlab/fts_tester.m unchanged and exports its variables and figures.
% The script clears the workspace, so paths come from the environment.
pkg load signal
graphics_toolkit gnuplot
set (0, "defaultfigurevisible", "off");
addpath (fileparts (mfilename ("fullpath")));
cd (getenv ("SHOULDER_MATLAB"));
source ("fts_tester.m");
out = getenv ("OUT_DIR");
fid = fopen (fullfile (out, "fts_tester_maxima.csv"), "w");
fprintf (fid, "f_max,f2_max,t_max,t2_max\n%.6f,%.6f,%.6f,%.6f\n", f_max, f2_max, t_max, t2_max);
fclose (fid);
fid = fopen (fullfile (out, "fts_tester_curves.csv"), "w");
fprintf (fid, "t1,f1,m1,t2,f2,m2\n");
fprintf (fid, "%.4f,%.6f,%.6f,%.4f,%.6f,%.6f\n", [f_time1(1:2900) f_mag(1:2900) t_mag(1:2900) f_time2(1:2900) f_mag2(1:2900) t_mag2(1:2900)]');
fclose (fid);
for k = 1:4
  print (k, fullfile (out, sprintf ("fts_tester_figure%d.png", k)), "-dpng", "-r100");
end
