<?php
final class RoutesTest extends PHPUnit\Framework\TestCase {
    public function testPolicy(): void {
        self::assertTrue(allowed('POST','predict'));
        self::assertFalse(allowed('GET','predict'));
        self::assertFalse(allowed('GET','../health'));
    }
}
