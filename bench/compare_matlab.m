% Warm, in-process solve time, excluding data import and result serialization.
s = load('.tools/bench-cases.mat');
ncase = numel(s.A);
x = cell(ncase,1);
ns = zeros(ncase,7);
for i = 1:ncase
    a = s.A{i};
    b = s.b{i};
    [x{i}, ns(i,:)] = measure(a,b);
end
disp(version);
disp(version('-blas'));
save('.tools/bench-matlab.mat','x','ns','-v7');

function [y, samples] = measure(a,b)
    samples = zeros(1,7);
    for j = 1:100
        y = a\b;
    end
    for k = 1:7
        t = tic;
        for j = 1:5000
            y = a\b;
        end
        samples(k) = toc(t)*1e9/5000;
    end
end
