#import <UIKit/UIKit.h>
@interface App:NSObject<UIApplicationDelegate>
@property(strong,nonatomic)UIWindow *window;
@end
@implementation App
-(BOOL)application:(UIApplication*)application didFinishLaunchingWithOptions:(NSDictionary*)opts{
 self.window=[[UIWindow alloc]initWithFrame:UIScreen.mainScreen.bounds];
 UIViewController *vc=[UIViewController new];vc.view.backgroundColor=UIColor.whiteColor;
 UIButton *b=[UIButton buttonWithType:UIButtonTypeSystem];
 b.frame=CGRectMake(30,120,220,80);[b setTitle:@"Open card" forState:UIControlStateNormal];
 [b addTarget:self action:@selector(change:) forControlEvents:UIControlEventTouchUpInside];
 [vc.view addSubview:b];self.window.rootViewController=vc;[self.window makeKeyAndVisible];return YES;
}
-(void)change:(UIButton*)b{[b setTitle:@"Card is open" forState:UIControlStateNormal];}
@end
int main(int c,char**v){@autoreleasepool{return UIApplicationMain(c,v,nil,NSStringFromClass(App.class));}}
