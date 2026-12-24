% Solve the same 64 equations in two orders with MATLAB backslash.
n = 64;
A = eye(n) - tril(ones(n), -1);
A(:, end) = 1;
b = sum(A, 2);  % The exact solution is the vector of ones.

for order = [1:n; 2 1 3:n]'
    x = A(order, :) \ b(order);
    residual = norm(A*x - b, inf);
    fprintf('First equation %d   residual %g   wrong entries %d\n', ...
            order(1), residual, nnz(x ~= 1));
end
