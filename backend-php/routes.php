<?php
function allowed(string $verb, string $path): bool {
    return in_array("$verb $path", ['GET health','GET schema','GET sample','GET results','POST predict'], true);
}
